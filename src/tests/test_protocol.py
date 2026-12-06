"""The protocol (3.7, 3.8), the early-beat summaries (3.8, 4.1.2) and the job machinery: shares, claims, resume,
merge. Uses a small Context on mock data, running only the cheap A1 jobs."""
import os
import shutil
import subprocess
import sys

import numpy
import pytest

from lsm_ecg.config import config
from lsm_ecg.config.settings import Settings
from lsm_ecg.environment import environment
from lsm_ecg.export.exporter import Exporter
from lsm_ecg.jobs import scheduling
from lsm_ecg.jobs.claims import Claims
from lsm_ecg.liquids import construction, loops
from lsm_ecg.plan import plan
from lsm_ecg.session.context import Context
from lsm_ecg.simulate.maass_simulator import MaassSimulator


@pytest.fixture(scope = "module")
def context(mockDirectory, tmp_path_factory):
    os.environ["LSM_AUTHORS_REPOSITORY"] = os.environ.get("LSM_AUTHORS_REPOSITORY", "/home/claude/ext/authors_repo")
    workDirectory = tmp_path_factory.mktemp("proto")
    settings = Settings.fromConstants(
        {
            "INPUT_DIRECTORY": mockDirectory[0],
            "WORK_DIRECTORY": str(workDirectory / "out"),
            "MODE": "SMOKE",
            "SMOKE_SECONDS": 60,
            "SMOKE_PER_BEAT_CONFIGURATIONS": (1, 10, 11),
            "STREAM_CONFIGURATIONS": (11,),
            "FIT_THREAD_COUNT": 2
        }
    )
    return Context(settings)


# ---------------------------------------------------------------- the notebook's settings
def testUnknownSettingNamesAreReported(capsys):
    """A setting under an old or misspelt name would do nothing: every upper-case name that is not a setting (nor one
    of the notebook's own names) is reported."""
    settings = Settings.fromConstants(
        {
            "INPUT_DIRECTORY": ".",
            "WORK_DIRECTORY": "/tmp/x",
            "MODE": "FULL",
            "SIM_BATCH": 4000,
            "SEGMENT_STEPS": 100,
            "CODE_DIRECTORY": ".",
            "MACHINE": "local",
            "machineSettings": {},
            "os": os
        }
    )
    reported = capsys.readouterr().out
    assert "SEGMENT_STEPS, SIM_BATCH" in reported and "CODE_DIRECTORY" not in reported and "MACHINE," not in reported
    assert settings.simulationBatchCount == 2000 and settings.constants == {
        "INPUT_DIRECTORY": ".",
        "WORK_DIRECTORY": "/tmp/x",
        "MODE": "FULL"
    }
    assert Settings.fromConstants(settings.constants) == settings           # a worker rebuilds the same settings


# ---------------------------------------------------------------- 3.7 picks
def testPicksHandExample():
    """3.7: run ranks (ties share their mean rank): 7 and 11 tie on mean rank; the higher mean macro F1 (11) wins
    (a). SVEB means 0.20, 0.20, 0.15: 3 and 7 tie; the lower number (3) wins (b)."""
    pickA, pickB, table = plan.pickFromTable(
        [3, 7, 11],
        [[0.60, 0.62, 0.62], [0.70, 0.65, 0.66], [0.50, 0.55, 0.545]],
        [[0.20, 0.25, 0.10], [0.30, 0.15, 0.20], [0.10, 0.20, 0.15]]
    )
    assert (pickA, pickB) == (11, 3)
    assert [row["mean_rank"] for row in table] == pytest.approx([7 / 3, 5.5 / 3, 5.5 / 3])
    pickA, pickB, _ = plan.pickFromTable([5, 6], [[0.5, 0.6], [0.5, 0.6]], [[0.3, 0.1], [0.3, 0.1]])
    assert (pickA, pickB) == (6, 5)                                   # the two ways can disagree


def testPlanStructure(context):
    """3.7, 3.8: from the start, the stage-1 rows over their grids on the CV splits and a calibration per front end of
    Maass's liquid (M1's and Q1's); every unit at the picks (a stage-1 row's final split, a control's every split), the
    refits, the memory test and the forgetting time wait behind a stand-in for the pick; DS2 is untouched by CV jobs."""
    workPlan, settings = context.workPlan, context.settings
    jobOfIdentifier = {job.identifier: job for job in workPlan.jobs()}
    crossValidationSplits = settings.splitNames[1:]
    perBeatFrontEnds = config.frontEndsOf(settings.perBeatConfigurations)
    assert {identifier for identifier in jobOfIdentifier if identifier.startswith("cal/")} == {
        f"cal/{config.frontEndTag(frontEnd)}" for frontEnd in perBeatFrontEnds
    }                                                 # Q1's grid holds M1's
    for row in ("A1", "B1", "Q1"):
        for frontEnd in perBeatFrontEnds:
            frontEndTag = config.frontEndTag(frontEnd)
            assert {f"{row}/{frontEndTag}/{split}" for split in crossValidationSplits} <= set(jobOfIdentifier)
            assert f"{row}/{frontEndTag}/final" not in jobOfIdentifier
        assert jobOfIdentifier[f"{row}/final (at {row}'s picks)"].run is None
    assert {f"M1/morph-robust-multi/{split}" for split in crossValidationSplits} <= set(jobOfIdentifier)
    for control, parent in config.PARENT_OF_ROW.items():
        assert jobOfIdentifier[f"{control}/(at {parent}'s picks)"].needs == [f"pick/{parent}"]
    assert set(jobOfIdentifier["pick/Q1"].needs) == {
        f"Q1/{config.frontEndTag(frontEnd)}/{split}" for frontEnd in perBeatFrontEnds for split in crossValidationSplits
    }
    assert jobOfIdentifier["Q1/morph-standard-rate/cv-r1f1"].needs == ["cal/morph-standard-rate"]
    assert {
        "memtest/(at M1's picks)",
        "forget/(at M1's picks)",
        "refit/M1/from30s (at M1's picks)",
        "refit/Q2/no201 (at Q1's picks)"
    } <= set(jobOfIdentifier)
    assert workPlan.refitVariantsOfRow["M1"] == ["from10s", "from20s", "from30s"]
    assert workPlan.refitVariantsOfRow["P1"] == ["from30s"]
    assert context.heartbeatData.evaluationRows("cv-r1f2")[0] == "DS1"      # CV runs are scored on DS1 only


def testFinalSplitRunsAtThePicksOnly(context):
    """3.8: once a row's pick is done, its final split (DS1 -> DS2) runs at the picked front ends only, with the picked
    configurations; its refits and its control follow the picks; M1's picks place the memory test and the forgetting
    time."""
    workPlan, resultStore = context.workPlan, context.resultStore
    picksOfRow = {"A1": [10], "M1": [11], "Q1": [1, 11]}
    for row, configurations in picksOfRow.items():
        environment.saveJSON({"row": row, "configs": configurations}, workPlan.picksPath(row))
        resultStore.markDone(f"pick/{row}")
    try:
        jobOfIdentifier = {job.identifier: job for job in workPlan.jobs()}
        finalOf = lambda row: {
            identifier for identifier in jobOfIdentifier if identifier.startswith(f"{row}/") and "final" in identifier
        }
        assert finalOf("A1") == {"A1/morph-robust-latency/final"}
        assert finalOf("Q1") == {"Q1/morph-standard-rate/final", "Q1/morph-robust-multi/final"}
        assert finalOf("B1") == {"B1/final (at B1's picks)"}
        assert workPlan.configurationsOf("A1", "final") == (10,)
        assert workPlan.configurationsOf("A1", "cv-r1f1") == context.settings.perBeatConfigurations
        assert workPlan.configurationsOf("Q2", "cv-r1f1") == (1, 11)
        assert jobOfIdentifier["A1/morph-robust-latency/final"].needs == ["pick/A1"]
        assert jobOfIdentifier["Q1/morph-standard-rate/final"].needs == ["cal/morph-standard-rate", "pick/Q1"]
        assert jobOfIdentifier["Q2/morph-standard-rate/cv-r1f1"].needs == [
            "cal/morph-standard-rate",
            "pick/Q1",
            "Q1/morph-standard-rate/final"
        ]
        assert jobOfIdentifier["refit/M1/morph-robust-multi/from30s"].needs == ["M1/morph-robust-multi/final"]
        assert jobOfIdentifier["refit/A1/morph-robust-latency/no201"].needsFiles == []
        assert "refit/B1/no201 (at B1's picks)" in jobOfIdentifier
        assert jobOfIdentifier["memtest/morph-robust-multi"].needs == [
            "cal/morph-robust-multi",
            "M1/morph-robust-multi/final"
        ]
        assert jobOfIdentifier["forget/morph-robust-multi"].needs == ["cal/morph-robust-multi"]
    finally:
        for row in picksOfRow:
            os.remove(workPlan.picksPath(row))
            os.remove(resultStore.markerPath(f"pick/{row}"))


def testSmokeAndFullSizes():
    full = Settings(inputDirectory = ".", workDirectory = "/tmp/x", mode = "FULL").derive()
    assert len(full.crossValidationSplits) == 12 and full.seeds == (2026, 69, 420)
    assert full.perBeatConfigurations == tuple(range(1, 25))
    assert full.subSteps == 28 and full.calibrationBeats == 500 and full.generalisationCopies == 125
    smoke = Settings(inputDirectory = ".", workDirectory = "/tmp/x", mode = "SMOKE").derive()
    assert len(smoke.crossValidationSplits) == 3 and smoke.workDirectory.endswith("_smoke")
    assert smoke.seeds == (2026, 69)


def testQ1IsMaassFedPerBeatAtItsOwnCalibration(context):
    """3.5, 3.7: Q1 is Maass's liquid of the seed with the encoding's input channels (M1's recurrent network) at its
    front end's own calibration, fed per beat (B1's path, from rest); Q2 is Q1's saved liquid without loops, after
    Q1's final unit. The calibration's rate-coded beats are the same on every call."""
    workPlan, seeds = context.workPlan, context.settings.seeds
    frontEnd = config.frontEndOf(1)                                   # morph, standard, rate coding (64 channels)
    frontEndTag = config.frontEndTag(frontEnd)
    assert workPlan.unitNeeds("Q1", frontEnd, "cv-r1f1") == [f"cal/{frontEndTag}"]
    assert workPlan.unitNeeds("Q2", frontEnd, "cv-r1f1") == [f"cal/{frontEndTag}", "pick/Q1", f"Q1/{frontEndTag}/final"]
    for row in ("Q1", "Q2"):
        assert workPlan.unitFunction(row, frontEnd, "cv-r1f1").__code__ is workPlan.unitFunction(
            "B1",
            frontEnd,
            "cv-r1f1"
        ).__code__                                     # the per-beat path
    environment.saveJSON(
        {"g": {str(seed): 2.5 for seed in seeds}, "input_scale": 0.007},
        workPlan.calibrationPath(frontEnd)
    )
    liquids, gains, inputSizes, _ = workPlan.perBeatLiquids("Q1", frontEnd, "cv-r1f1", seeds, None)
    for liquid, seed in zip(liquids, seeds):
        m1Liquid = construction.maassLiquid(seed)
        assert liquid.inputWeights.shape == (config.RATE_CHANNELS, liquid.neuronCount)
        for name in ("presynapticNeurons", "postsynapticNeurons", "weights", "utilisations", "isExcitatory"):
            assert numpy.array_equal(getattr(liquid, name), getattr(m1Liquid, name))
        assert numpy.array_equal(liquid.inputNeuronMask, m1Liquid.inputNeuronMask)
    assert gains == [2.5] * len(seeds) and inputSizes == [0.007] * len(seeds)
    simulator = MaassSimulator(liquids, gains, inputSizes, context.settings.subSteps, context.device)
    voltages = simulator.initialState(3)["voltage"]
    assert float(voltages.max()) == float(voltages.min()) == pytest.approx(config.REST_LEVEL)   # from rest
    for liquid, seed in zip(liquids, seeds):
        workPlan.saveLiquid(liquid, workPlan.liquidPath("Q1", frontEnd, "final", seed))
    assert workPlan.liquidPath(
        "Q1",
        frontEnd,
        "cv-r1f1",
        seeds[0]
    ) == workPlan.liquidPath("Q1", frontEnd, "final", seeds[0])
    controls, controlGains, controlInputSizes, _ = workPlan.perBeatLiquids("Q2", frontEnd, "cv-r1f1", seeds, None)
    assert controlGains == gains and controlInputSizes == inputSizes
    for control, liquid, seed in zip(controls, liquids, seeds):
        if seed in config.LIQUID_SEEDS:
            assert control.metadata["loopRemoval"] == "stored exact minimum"
        removedCount = control.metadata["removedSynapses"]
        assert 0 < removedCount < liquid.synapseCount and control.synapseCount == liquid.synapseCount - removedCount
        assert loops.isLoopFree(control.neuronCount, control.presynapticNeurons, control.postsynapticNeurons)
        assert numpy.array_equal(control.inputWeights, liquid.inputWeights)
    spikesOf = workPlan.calibrationBeats(frontEnd)
    spikes = spikesOf([0, 2, 5])
    assert spikes.shape == (3, config.SEGMENT_LENGTH, config.RATE_CHANNELS)
    assert numpy.array_equal(spikesOf([0, 2, 5]), spikes)
    os.remove(workPlan.calibrationPath(frontEnd))
    for seed in seeds:
        os.remove(workPlan.liquidPath("Q1", frontEnd, "final", seed))


# ---------------------------------------------------------------- shares and claims
def testSharesPartitionThePlan():
    """The N shares together are the whole plan, nothing twice; every machine computes the same shares."""
    generator = numpy.random.default_rng(0)
    units = [(float(generator.uniform(0.1, 10)), ("u", i)) for i in range(200)]
    for shareCount in (1, 2, 3, 5):
        shareOfUnit = scheduling.longestFirstShares(units, shareCount)
        assert set(shareOfUnit) == {key for _, key in units}
        assert shareOfUnit == scheduling.longestFirstShares(units, shareCount)
        loadOfShare = {}
        for cost, key in units:
            loadOfShare[shareOfUnit[key]] = loadOfShare.get(shareOfUnit[key], 0) + cost
        assert len(loadOfShare) == shareCount and max(loadOfShare.values()) - min(loadOfShare.values()) <= 10.0


def testClaimsNoJobTwice(context):
    """A job claimed by a live process cannot be claimed by another; once that process is gone, its claim is
    stale."""
    codeDirectory = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    otherProcessCode = "\n".join(
        [
            "import os",
            "import sys",
            "import time",
            f"sys.path.insert(0, {codeDirectory!r})",
            "from lsm_ecg.jobs.claims import Claims",
            "class Stub:",
            "    pass",
            "otherContext = Stub()",
            "otherContext.settings = Stub()",
            "otherContext.settings.workerIndex = 9",
            "otherContext.tag = 'other'",
            f"otherContext.settings.path = lambda *parts: os.path.join({context.settings.workDirectory!r}, *parts)",
            "claims = Claims(otherContext)",
            "print(claims.claim('A1/test-job'), flush=True)",
            "time.sleep(60)"
        ]
    )
    process = subprocess.Popen([sys.executable, "-c", otherProcessCode], stdout = subprocess.PIPE, text = True)
    assert process.stdout.readline().strip() == "True"
    claims = Claims(context)
    assert claims.claim("A1/test-job") is False
    assert claims.others() == ["A1/test-job"]
    process.kill()
    process.wait()
    assert claims.claim("A1/test-job") is True
    claims.release("A1/test-job")
    assert not os.path.exists(claims.path("A1/test-job"))


# ---------------------------------------------------------------- resume, merge
def testResumeAndMerge(context, tmp_path):
    """A1's jobs run; a second session finds them done and runs nothing; a job whose marker and fits are removed
    is redone, alone. A merge copies only what the folder lacks."""
    resultStore = context.resultStore
    isA1Job = lambda job: job.identifier.startswith("A1/") and job.run is not None     # (not the final's stand-in)
    jobsRun = scheduling.runJobs(context, context.workPlan.jobs, only = isA1Job)
    a1Jobs = [job.identifier for job in context.workPlan.jobs() if isA1Job(job)]
    assert jobsRun == len(a1Jobs) and all(resultStore.isDone(job) for job in a1Jobs)
    assert scheduling.runJobs(context, context.workPlan.jobs, only = isA1Job) == 0
    removedJob = "A1/morph-robust-multi/cv-r1f2"
    os.remove(resultStore.markerPath(removedJob))
    removedFits = [
        resultStore.fitIdentifier("A1", configuration, None, "cv-r1f2") for configuration in (11, 12)
        if configuration in context.settings.perBeatConfigurations
    ]
    keptFit = resultStore.fitIdentifier("A1", 11, None, "cv-r1f1")
    keptFitTime = os.path.getmtime(resultStore.fitPaths(keptFit)[0])
    for fit in removedFits:
        for path in resultStore.fitPaths(fit):
            os.remove(path)
    assert scheduling.runJobs(context, context.workPlan.jobs, only = isA1Job) == 1
    assert resultStore.isDone(removedJob) and all(resultStore.fitDone(fit) for fit in removedFits)
    assert os.path.getmtime(resultStore.fitPaths(keptFit)[0]) == keptFitTime       # others untouched
    # merge: another folder holding one fit this one lacks (and one it has)
    otherDirectory = tmp_path / "other"
    shutil.copytree(
        context.settings.workDirectory,
        otherDirectory,
        ignore = shutil.ignore_patterns("scratch", "claims", "export", "logs")
    )
    os.remove(resultStore.fitPaths(removedFits[0])[0])
    os.remove(resultStore.fitPaths(removedFits[0])[1])
    fileCountBefore = len(os.listdir(context.settings.path("fits")))
    manifest = environment.loadJSON(os.path.join(otherDirectory, "manifest.json"))
    environment.saveJSON(manifest, os.path.join(otherDirectory, "manifest.json"))
    report = scheduling.mergeFrom(context, [str(otherDirectory)])
    assert report["dirs"][0]["files_copied"] == 2 and not report["conflicts"]
    assert len(os.listdir(context.settings.path("fits"))) == fileCountBefore + 2


# ---------------------------------------------------------------- 3.8 test sets and early beats
def testTestSets(context):
    """3.8"""
    exporter = Exporter(context)
    beats = context.heartbeatData.beatsOfSet["DS2"]
    assert exporter.testsFor("DS1") == [
        "DS2",
        "DS2-no202",
        "DS2-no232",
        "DS2-from10s",
        "DS2-from20s",
        "DS2-from30s",
        "DS2-from60s"
    ]
    assert exporter.testsFor("DS1-from30s") == ["DS2-from30s"] and exporter.testsFor("cv-r1f1") == ["val"]
    assert exporter.testsFor("DS1-no201") == ["DS2", "DS2-no202", "DS2-no232"]
    assert not (beats["record"][exporter.testMask("DS2-no202")] == "202").any()
    assert not (beats["record"][exporter.testMask("DS2-no232")] == "232").any()
    assert (beats["rPeak"][exporter.testMask("DS2-from30s")] >= 30 * 360).all()


def testRunPositionsHandSequence(context, monkeypatch):
    """3.8: beats N A A A N N A N (record order, one record): run groups and positions by hand."""
    exporter = Exporter(context)
    labels = numpy.array([0, 1, 1, 1, 0, 0, 1, 0])
    fakeBeats = {
        "label": labels[::-1].copy(),
        "record": numpy.array(["232"] * 8),
        "rPeak": numpy.arange(8)[::-1] * 300 + 400,
        "symbol": numpy.array(["N"] * 8),
        "rrIntervals": numpy.zeros((8, 3))
    }
    monkeypatch.setitem(context.heartbeatData.beatsOfSet, "DS2", fakeBeats)
    groups, positions = exporter.runs("DS2")
    groups, positions = groups[::-1], positions[::-1]                 # back to record order
    assert list(positions) == [0, 1, 2, 3, 0, 0, 1, 0]
    assert list(groups) == [
        "other",
        "SVEB, first of a run",
        "SVEB, second of a run",
        "SVEB, third or later",
        "N, after an SVEB beat",
        "N, after a normal beat",
        "SVEB, first of a run",
        "N, after an SVEB beat"
    ]


def testScorePercentile(context, monkeypatch):
    """4.1.2: the share of reference beats (non-SVEB beats of records other than 232) with a lower score, ties
    half."""
    exporter = Exporter(context)
    fakeBeats = {
        "label": numpy.array([0, 0, 0, 1, 0, 2]),
        "record": numpy.array(["100", "100", "100", "100", "232", "105"]),
        "rPeak": numpy.zeros(6, int),
        "symbol": numpy.array(["N"] * 6),
        "rrIntervals": numpy.zeros((6, 3))
    }
    monkeypatch.setitem(context.heartbeatData.beatsOfSet, "DS2", fakeBeats)
    scores = numpy.array([1.0, 2.0, 3.0, 2.5, 9.0, 2.0])             # reference: rows 0, 1, 2, 5 -> scores 1, 2, 3, 2
    percentiles = exporter.scorePercentile(scores)
    assert percentiles[3] == pytest.approx(3 / 4)                    # 2.5 beats 1, 2, 2
    assert percentiles[1] == pytest.approx((1 + 0.5 * 2) / 4)        # 2.0: beats 1; ties with two 2s (half each)
    assert percentiles[4] == pytest.approx(1.0)


def testEarlyClassCountsAddUp(context):
    """3.8"""
    rows = Exporter(context).classCounts()
    for setName in ("DS1", "DS2"):
        totals = numpy.bincount(context.heartbeatData.beatsOfSet[setName]["label"], minlength = 3)
        for cutoff in (10, 20, 30, 60):
            rowOfPart = {
                row["part"]: row for row in rows
                if row["ds"] == setName and row["record"] == "all" and row["cutoff_s"] == cutoff
            }
            assert [
                rowOfPart["before"][className] + rowOfPart["from"][className] for className in config.CLASSES
            ] == totals.tolist()


# ---------------------------------------------------------------- classes that check their own state
def testGPUAndSwitchSettings():
    """GPU: "ALL", a list of GPU numbers (or "cpu"), or "CPUn" (n workers on the CPU); a GPU the machine lacks stops
    the session. STACK_SEEDS / CHUNK_RECORDS: "AUTO", True or False."""
    from lsm_ecg.session import session
    makeSettings = lambda **values: Settings(
        inputDirectory = ".",
        workDirectory = "/tmp/x",
        mode = "FULL",
        **values
    ).derive()
    assert session.gpuIndices(makeSettings(gpu = "CPU3")) == ["cpu", "cpu", "cpu"]
    assert session.gpuIndices(makeSettings(gpu = ["cpu"])) == ["cpu"]
    for wrong in ("all", "CPU0", "GPU2", [], [-1], ["gpu"]):
        with pytest.raises(ValueError):
            makeSettings(gpu = wrong)
    gpuCount = session.torch.cuda.device_count() if session.torch.cuda.is_available() else 0
    with pytest.raises(ValueError, match = "has no GPU"):
        session.gpuIndices(makeSettings(gpu = [gpuCount]))
    for wrong in ("auto", "yes", 1.5):
        with pytest.raises(ValueError):
            makeSettings(stackSeeds = wrong)
    assert makeSettings(stackSeeds = "AUTO", chunkRecords = True).isDerived


def testSettingsAreDerivedOnce():
    settings = Settings(inputDirectory = ".", workDirectory = "/tmp/x", mode = "SMOKE")
    with pytest.raises(ValueError):
        settings.path("done")
    derived = settings.derive()
    assert derived.path("done") == "/tmp/x_smoke/done"
    with pytest.raises(ValueError):
        derived.derive()


def testAClaimIsHeldOnce(context):
    claims = Claims(context)
    assert claims.claim("A1/held-once") is True
    assert claims.claim("A1/held-once") is False                  # this process holds it already
    claims.release("A1/held-once")
    assert claims.claim("A1/held-once") is True
    claims.release("A1/held-once")


def testFitPoolFinishesAJobAfterItsRunPartAndItsFits(context):
    """The marker is written only once the run part has ended and the last fit has ended; busy covers the job from
    markStarted to then; a failed run part notes the failure and releases the claim after its fits."""
    import threading
    from lsm_ecg.jobs.fit_pool import FitPool
    released = []
    fitPool = FitPool(context.resultStore, 2, released.append)
    resultStore = context.resultStore
    for job, runFails in (("A1/pool-test-ok", False), ("A1/pool-test-failed", True)):
        assert not fitPool.busy(job)
        fitPool.markStarted(job)
        assert fitPool.busy(job)                                    # the run part is running, no fit yet
        fitMayEnd = threading.Event()
        fitPool.submit(job, fitMayEnd.wait)
        if runFails:
            fitPool.runFailed(job, "RuntimeError: test")
        else:
            fitPool.close(job, lambda: (True, ""))
        assert fitPool.busy(job) and not resultStore.isDone(job) and job not in released
        fitMayEnd.set()
        fitPool.wait(0)
        assert not fitPool.busy(job) and released[-1] == job
        assert resultStore.isDone(job) is (not runFails)
        assert fitPool.hasFailed(job) is runFails
        assert scheduling.failedThisSession(resultStore, job) is runFails
        if not runFails:
            os.remove(resultStore.markerPath(job))


def testFitPoolNotesAFailingCheck(context):
    """An error inside finish (here: the check raises) becomes a failure; the claim is released anyway."""
    from lsm_ecg.jobs.fit_pool import FitPool
    released = []
    fitPool = FitPool(context.resultStore, 1, released.append)

    def brokenCheck():
        raise OSError("disk gone")
    fitPool.markStarted("A1/pool-test-check")
    fitPool.close("A1/pool-test-check", brokenCheck)
    assert released == ["A1/pool-test-check"] and not fitPool.busy("A1/pool-test-check")
    assert fitPool.hasFailed("A1/pool-test-check") and not context.resultStore.isDone("A1/pool-test-check")


def testSavedStatesAreNotSimulatedAgain(context):
    """A unit restarted after its simulation only redoes its fits: a seed is simulated again only when its states,
    its statistics or a liquid it keeps are missing."""
    workPlan, frontEnd, seed = context.workPlan, config.frontEndOf(11), context.settings.seeds[0]
    for row, keepLiquid in (("B2", False), ("B1", True)):
        assert workPlan.mustSimulate(row, frontEnd, "final", seed, keepLiquid)
        paths = [workPlan.statePath(row, frontEnd, seed, setName) for setName in ("DS1", "DS2")]
        paths += [workPlan.statsPath(row, frontEnd, seed)] + (
            [workPlan.liquidPath(row, frontEnd, "final", seed)] if keepLiquid else []
        )
        for path in paths:
            os.makedirs(os.path.dirname(path), exist_ok = True)
            open(path, "w").close()
        assert not workPlan.mustSimulate(row, frontEnd, "final", seed, keepLiquid)
        os.remove(paths[1])
        assert workPlan.mustSimulate(row, frontEnd, "final", seed, keepLiquid)
        for path in paths:
            if os.path.exists(path):
                os.remove(path)
    cvPath = workPlan.crossValidationStatePath("B2", frontEnd, seed, "cv-r1f1")
    assert workPlan.mustSimulate("B2", frontEnd, "cv-r1f1", seed, False)
    open(cvPath, "w").close()
    assert not workPlan.mustSimulate("B2", frontEnd, "cv-r1f1", seed, False)
    os.remove(cvPath)


def testPicksMustBeDone(context):
    with pytest.raises(FileNotFoundError):
        context.workPlan.picks("P1")
