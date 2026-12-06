"""The work (3.7, 3.8): every job of the plan and what it does.

    cal/<front end>             Maass's input size and gain for a front end of M1 or Q1            (GPU)
    <row>/<front end>/<split>   a model on one split: its liquids, its states, its readout fits    (GPU + CPU)
                                A1, B1, P1, M1, Q1 over their grids on the CV splits, and on the final split (DS1
                                -> DS2) at their picks only (stage 1); B2, P2, M2, Q2 at their parent's picks on
                                every split (stage 2)
    pick/<row>                  the two picks of A1, B1, P1, M1, Q1 from their CV runs             (CPU, any machine)
    refit/<row>/<fe>/<variant>  readouts refitted on the saved DS1 -> DS2 states at the picks: from<k>s (beats at
                                least k s into their record: 30 s for P1, P2, M1, M2; also 10, 20, 60 s for M1), no201
    memtest/<front end>         the memory test at Maass's scaling and at M1's settings, at M1's picks   (GPU)
    forget/<front end>          M1's forgetting time, at M1's picks                                  (GPU)
Q1 is Maass's liquid fed per beat (3.5), each beat from rest, 650 steps, over the per-beat grid with its own picks;
its liquid for a seed is M1's network with as many input channels as the encoding has, at its front end's own
calibration. Q2 is Q1 without loops. A job that needs a pick appears once the pick is done, and
until then a stand-in (no run) holds its place in the status. The plan is rebuilt from what is done."""
import dataclasses
import os
import pickle
import time

import numpy
import torch

from lsm_ecg import calibrate
from lsm_ecg import utilities
from lsm_ecg.config import config
from lsm_ecg.encode import encode, normalisation
from lsm_ecg.encode.stream_encoder import StreamEncoder
from lsm_ecg.environment import environment
from lsm_ecg.jobs import scheduling
from lsm_ecg.jobs.job import Job
from lsm_ecg.liquids import construction
from lsm_ecg.plan import plan
from lsm_ecg.readout import readout
from lsm_ecg.readout.prepared_features import PreparedFeatures
from lsm_ecg.simulate import simulate


class WorkPlan:
    """The plan's jobs and what each one does. Contract: one thread uses it (the job loop's, or a check's); the fit
    tasks it queues only use the arrays handed to them. It reads what is done from the files, so it needs no other
    order of calls: a job whose inputs are missing stops with an error naming the missing file."""

    def __init__(self, context):
        self.context, self.settings, self.heartbeatData = context, context.settings, context.heartbeatData
        settings = self.settings
        self.gridOfRow = {
            "A1": settings.perBeatConfigurations,
            "B1": settings.perBeatConfigurations,
            "P1": tuple(sorted(settings.streamConfigurations)),
            "M1": tuple(sorted(settings.streamConfigurations)),
            "Q1": settings.perBeatConfigurations
        }
        withinSmokeRecords = lambda values: [
            value for value in values if not settings.smoke or value <= self.heartbeatData.smokeSeconds - 10
        ]
        dropVariant = [f"from{int(settings.dropSeconds)}s"] if withinSmokeRecords([settings.dropSeconds]) else []
        self.refitVariantsOfRow = {
            "P1": list(dropVariant),
            "P2": list(dropVariant),
            "M2": list(dropVariant),
            "M1": [
                f"from{int(value)}s" for value in
                sorted(withinSmokeRecords({settings.dropSeconds, *settings.otherCutoffs}))
            ]
        }
        self.frontEndCache = {}

    # ---------------------------------------------------------------- paths
    def path(self, *parts):
        return self.settings.path(*parts)

    def liquidPath(self, row, frontEnd, split, seed):
        if row in config.SEED_ONLY_LIQUID_ROWS:
            return self.path("liquids", row, config.frontEndTag(frontEnd), f"s{seed}.pkl")     # one for every split
        return self.path("liquids", row, config.frontEndTag(frontEnd), f"{split}__s{seed}.pkl")

    def statsPath(self, row, frontEnd, seed):
        return self.path("liquids", row, config.frontEndTag(frontEnd), f"s{seed}_stats.json")

    def activityPath(self, row, frontEnd, seed):
        return self.path("liquids", row, config.frontEndTag(frontEnd), f"s{seed}_activity.npz")

    def statePath(self, row, frontEnd, seed, setName):
        return self.path("states", f"{row}__{config.frontEndTag(frontEnd)}__s{seed}__{setName}.npy")

    def crossValidationStatePath(self, row, frontEnd, seed, split):
        return os.path.join(
            self.context.resultStore.crossValidationStateDirectory,
            f"{row}__{config.frontEndTag(frontEnd)}__s{seed}__{split}.npy"
        )

    def calibrationPath(self, frontEnd):
        return self.path("liquids", f"maass_calibration__{config.frontEndTag(frontEnd)}.json")

    def picksPath(self, row):
        return self.path("picks", f"{row}.json")

    # ---------------------------------------------------------------- what each row runs
    def seedsOf(self, row):
        return (None,) if row == "A1" else self.settings.seeds

    def picks(self, row):
        """The configurations the row's pick chose (3.7); the pick must be done."""
        return tuple(self.requiredJSON(self.picksPath(row))["configs"])

    def requiredJSON(self, path):
        """A file a job needs: missing means the job it comes from has not run (or not on this machine)."""
        value = environment.loadJSON(path)
        if (value is None):
            raise FileNotFoundError(f"{path} is needed and missing (has the job that writes it run on this machine?)")
        return value

    def pickedRowOf(self, row):
        """The row whose picks a row runs at: itself (stage 1) or its parent (stage 2)."""
        return row if row in self.gridOfRow else config.PARENT_OF_ROW[row]

    def configurationsOf(self, row, split):
        """The configurations a row runs on a split: its grid on a CV split (stage 1); on the final split, and on
        every split of a control, the picks only (3.8)."""
        if (row in self.gridOfRow and split != "final"):
            return self.gridOfRow[row]
        return self.picks(self.pickedRowOf(row))

    def keepsLiquid(self, row, split):
        """Whether a unit saves its liquids for its control: B1's and P1's on every split (A_in is the split's), M1's
        and Q1's on the final split (one liquid for every split)."""
        return row in ("B1", "P1") or (row in config.SEED_ONLY_LIQUID_ROWS and split == "final")

    def calibrationFrontEnds(self):
        """The front ends Maass's liquid runs on: M1's grid and Q1's."""
        return config.frontEndsOf(set(self.gridOfRow["M1"]) | set(self.gridOfRow["Q1"]))

    def fitsDone(self, row, configurations, training):
        resultStore = self.context.resultStore
        return all(
            resultStore.fitDone(resultStore.fitIdentifier(row, configuration, seed, training))
            for configuration in configurations for seed in self.seedsOf(row)
        )

    # ---------------------------------------------------------------- front ends
    def normalised(self, filterName, normalisationName, split):
        """DS1 beats (and DS2's, for the final split) normalised as the split's front end: robust with the
        percentiles of the split's training beats (3.6). The last two are kept."""
        cacheKey = (filterName, normalisationName, split)
        if cacheKey not in self.frontEndCache:
            while len(self.frontEndCache) >= 2:
                self.frontEndCache.pop(next(iter(self.frontEndCache)))
            authorsCode, beatsOfSet = self.context.authorsCode, self.heartbeatData.beatsOfSet
            segmentsDS1 = beatsOfSet["DS1"]["segments"][filterName]
            percentiles = (
                normalisation.robustPercentiles(authorsCode, segmentsDS1[self.heartbeatData.splitTrainingRows(split)])
                if normalisationName == "robust" else None
            )
            normalisedDS2 = (
                normalisation.normalise(
                    authorsCode,
                    beatsOfSet["DS2"]["segments"][filterName],
                    normalisationName,
                    percentiles
                ) if split == "final" else None
            )
            self.frontEndCache[cacheKey] = (
                normalisation.normalise(authorsCode, segmentsDS1, normalisationName, percentiles),
                normalisedDS2,
                percentiles
            )
        return self.frontEndCache[cacheKey]

    def encoderCounts(self, normalisedBeats, frontEnd, split, setName):
        """A1's features: the encoded input counted in the same 32 windows of 20 steps, (n, 32 x channels) uint8."""
        counts = numpy.zeros(
            (len(normalisedBeats), config.WINDOW_COUNT * config.INPUT_CHANNELS_OF_ENCODING[frontEnd[2]]),
            numpy.uint8
        )
        for start, spikes in encode.batches(
            self.context.authorsCode,
            normalisedBeats,
            frontEnd[2],
            self.context.device,
            self.settings.simulationBatchCount,
            (config.frontEndTag(frontEnd), split, setName)
        ):
            counts[start:start + len(spikes)] = encode.windowCounts(spikes).reshape(len(spikes), -1).cpu().numpy()
        return counts

    def inputActivity(self, normalisedDS1, frontEnd, split):
        return encode.inputActivity(
            self.context.authorsCode,
            normalisedDS1,
            self.heartbeatData.splitTrainingRows(split),
            frontEnd[2],
            self.context.device,
            self.settings.simulationBatchCount,
            (config.frontEndTag(frontEnd), split, "DS1")
        )

    # ---------------------------------------------------------------- fits
    def submitFits(self, job, row, frontEnd, seed, training, configurations, featuresDS1, featuresDS2, after = None):
        """The readouts of the configurations on one training matrix (one scaling shared by the SVM and the logistic
        regression)."""
        resultStore, heartbeatData = self.context.resultStore, self.heartbeatData
        remaining = [
            configuration for configuration in configurations
            if not resultStore.fitDone(resultStore.fitIdentifier(row, configuration, seed, training))
        ]
        if not remaining:
            if after:
                after()
            return

        def task():
            trainingRows = heartbeatData.trainingRows(training)
            evaluationSet, evaluationRows = heartbeatData.evaluationRows(training)
            evaluationFeatures = featuresDS1 if evaluationSet == "DS1" else featuresDS2
            labels = heartbeatData.beatsOfSet["DS1"]["label"][trainingRows]
            preparedFeatures = PreparedFeatures(featuresDS1, trainingRows)
            for configuration in remaining:
                startTime = time.time()
                classifier = readout.fit(
                    preparedFeatures,
                    labels,
                    config.LOSS_OF_READOUT[config.CONFIGURATIONS[configuration][3]],
                    readout.shuffleSeedOf(training)
                )
                predictions, scores = readout.predict(preparedFeatures, classifier, evaluationFeatures, evaluationRows)
                fitIdentifier = resultStore.fitIdentifier(row, configuration, seed, training)
                measures = resultStore.saveFit(
                    fitIdentifier,
                    {
                        "row": row,
                        "config": int(configuration),
                        "seed": seed,
                        "train": training,
                        "front_end": config.frontEndTag(frontEnd),
                        "readout": config.CONFIGURATIONS[configuration][3],
                        "n_train": int(len(trainingRows))
                    },
                    evaluationSet,
                    evaluationRows,
                    heartbeatData.beatsOfSet[evaluationSet]["label"][evaluationRows],
                    predictions,
                    scores,
                    preparedFeatures = preparedFeatures if training == "DS1" else None,
                    classifier = classifier if training == "DS1" else None,
                    seconds = time.time() - startTime
                )
                environment.log(
                    f"    fit {fitIdentifier}: macro F1 {measures['macro_f1']:.4f}, SVEB F1 "
                    f"{measures['f1_SVEB']:.3f}, VEB F1 {measures['f1_VEB']:.3f}"
                )
        self.context.fitPool.submit(job, task, after = after)
        self.context.fitPool.wait(self.settings.maxPendingFitCount)

    def unitCheck(self, row, frontEnd, split, configurations):
        def check():
            training = "DS1" if split == "final" else split
            if not self.fitsDone(row, configurations, training):
                return False, "missing fits"
            if row != "A1" and split == "final":
                for seed in self.settings.seeds:
                    neededPaths = (
                        [self.statePath(row, frontEnd, seed, setName) for setName in ("DS1", "DS2")]
                        + [self.statsPath(row, frontEnd, seed)]
                    )
                    if row in config.STREAM_ROWS:
                        neededPaths.append(self.activityPath(row, frontEnd, seed))
                    missingPaths = [path for path in neededPaths if not os.path.exists(path)]
                    if missingPaths:
                        return False, f"missing {os.path.basename(missingPaths[0])}"
            if self.keepsLiquid(row, split):
                if any(not os.path.exists(self.liquidPath(row, frontEnd, split, seed)) for seed in self.settings.seeds):
                    return False, "missing liquid"
            return True, ""
        return check

    # ---------------------------------------------------------------- A1
    def runA1(self, frontEnd, split):
        job = f"A1/{config.frontEndTag(frontEnd)}/{split}"
        configurations = config.configurationsAt(self.configurationsOf("A1", split), frontEnd)
        training = "DS1" if split == "final" else split
        if not self.fitsDone("A1", configurations, training):
            normalisedDS1, normalisedDS2, _ = self.normalised(frontEnd[0], frontEnd[1], split)
            featuresDS1 = self.encoderCounts(normalisedDS1, frontEnd, split, "DS1")
            featuresDS2 = (
                self.encoderCounts(normalisedDS2, frontEnd, split, "DS2") if normalisedDS2 is not None else None
            )
            self.submitFits(job, "A1", frontEnd, None, training, configurations, featuresDS1, featuresDS2)
        self.context.fitPool.close(job, self.unitCheck("A1", frontEnd, split, configurations))

    # ---------------------------------------------------------------- liquids on disk
    def saveLiquid(self, liquid, path):
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok = True)
            with open(path + ".tmp", "wb") as file:
                pickle.dump(liquid, file, protocol = 4)
            os.replace(path + ".tmp", path)

    @staticmethod
    def loadLiquid(path):
        with open(path, "rb") as file:
            return pickle.load(file)

    def controlOf(self, row, frontEnd, split, seed):
        """A control: its parent's saved liquid without loops (3.7); M1's and Q1's is the same on every split."""
        parent = self.loadLiquid(self.liquidPath(config.PARENT_OF_ROW[row], frontEnd, split, seed))
        control = construction.withoutLoops(parent)
        environment.log(
            f"    {row} {config.frontEndTag(frontEnd)} {split} seed {seed}: without loops, "
            f"{control.metadata['removedSynapses']} of {parent.synapseCount} synapses removed "
            f"({control.metadata['loopRemoval']})"
        )
        return control

    def firingStats(self, liquids, spikes, seconds, extra):
        """Per liquid: mean rate (Hz) over all neurons and by type, share of silent neurons; spikes (L, N) summed."""
        statistics = []
        for i, liquid in enumerate(liquids):
            rates = spikes[i] / seconds
            statistics.append(
                {
                    "rate_hz": float(rates.mean()),
                    "rate_E_hz": float(rates[liquid.isExcitatory].mean()),
                    "rate_I_hz": float(rates[~liquid.isExcitatory].mean()),
                    "silent_share": float((spikes[i] == 0).mean()),
                    "neurons": int(liquid.neuronCount),
                    "synapses": int(liquid.synapseCount),
                    "seconds_of_input": float(seconds),
                    **extra[i]
                }
            )
        return statistics

    # ---------------------------------------------------------------- B1, B2, Q1, Q2: per beat
    def mustSimulate(self, row, frontEnd, split, seed, keepLiquid):
        """Whether a seed of a liquid unit must be simulated (again): a liquid it keeps is missing, or its states are
        (on the final split: DS1's and DS2's, and the firing statistics; on a CV run: its cv_states file). Saved
        states are never simulated again: a unit restarted after its simulation only redoes its fits."""
        if (keepLiquid and not os.path.exists(self.liquidPath(row, frontEnd, split, seed))):
            return True
        if (split == "final"):
            return not (
                all(os.path.exists(self.statePath(row, frontEnd, seed, setName)) for setName in ("DS1", "DS2"))
                and os.path.exists(self.statsPath(row, frontEnd, seed))
            )
        return not os.path.exists(self.crossValidationStatePath(row, frontEnd, seed, split))

    def runPerBeat(self, row, frontEnd, split):
        job = f"{row}/{config.frontEndTag(frontEnd)}/{split}"
        configurations = config.configurationsAt(self.configurationsOf(row, split), frontEnd)
        isFinal, training = split == "final", ("DS1" if split == "final" else split)
        resultStore = self.context.resultStore
        keepLiquid = self.keepsLiquid(row, split)
        neededSeeds = [
            seed for seed in self.settings.seeds
            if not all(
                resultStore.fitDone(resultStore.fitIdentifier(row, configuration, seed, training))
                for configuration in configurations
            )
            or (
                isFinal and not all(
                    os.path.exists(self.statePath(row, frontEnd, seed, setName)) for setName in ("DS1", "DS2")
                )
            )
            or (keepLiquid and not os.path.exists(self.liquidPath(row, frontEnd, split, seed)))
        ]
        simulatedSeeds = [seed for seed in neededSeeds if self.mustSimulate(row, frontEnd, split, seed, keepLiquid)]
        if simulatedSeeds:
            normalisedDS1, normalisedDS2, percentiles = self.normalised(frontEnd[0], frontEnd[1], split)
            liquids, gains, inputSizes, informationOfLiquid = self.perBeatLiquids(
                row,
                frontEnd,
                split,
                simulatedSeeds,
                normalisedDS1
            )
            startTime = time.time()
            windowCountsOfSet = {
                setName: [
                    numpy.zeros((len(normalisedBeats), config.WINDOW_COUNT * liquid.neuronCount), numpy.uint8)
                    for liquid in liquids
                ]
                for setName,
                normalisedBeats in (("DS1", normalisedDS1), ("DS2", normalisedDS2)) if normalisedBeats is not None
            }
            spikes = numpy.zeros((len(liquids), liquids[0].neuronCount))
            for setName, normalisedBeats in (("DS1", normalisedDS1), ("DS2", normalisedDS2)):
                if normalisedBeats is None:
                    continue
                for group in self.stackGroups(liquids, row):
                    simulator = simulate.makeSimulator(
                        [liquids[i] for i in group],
                        self.context.device,
                        gains = [gains[i] for i in group],
                        inputSizes = [inputSizes[i] for i in group],
                        subSteps = self.settings.subSteps
                    )
                    runner = None
                    for start, inputSpikes in encode.batches(
                        self.context.authorsCode,
                        normalisedBeats,
                        frontEnd[2],
                        self.context.device,
                        self.settings.simulationBatchCount,
                        (config.frontEndTag(frontEnd), split, setName)
                    ):
                        windowCounts, neuronSpikes, runner = simulate.runBeats(simulator, inputSpikes, runner = runner)
                        windowCounts = windowCounts.cpu().numpy()
                        for iStacked, iLiquid in enumerate(group):
                            windowCountsOfSet[setName][iLiquid][start:start + len(inputSpikes)] = (
                                windowCounts[iStacked].reshape(len(inputSpikes), -1)
                            )
                        if setName == "DS1":
                            spikes[group] += neuronSpikes.cpu().numpy()
                    del simulator, runner
            seconds = time.time() - startTime
            self.context.timings.setdefault(f"{row}_sim", []).append(
                {
                    "front_end": config.frontEndTag(frontEnd),
                    "split": split,
                    "seeds": simulatedSeeds,
                    "seconds": seconds,
                    "beats": int(len(normalisedDS1) + (len(normalisedDS2) if isFinal else 0))
                }
            )
            statistics = self.firingStats(
                liquids,
                spikes,
                len(normalisedDS1) * config.WINDOW_SPAN / config.SAMPLING_RATE,
                [
                    {
                        "split": split,
                        "seed": seed,
                        "front_end": config.frontEndTag(frontEnd),
                        "percentiles": percentiles,
                        **informationOfLiquid[i]
                    }
                    for i,
                    seed in enumerate(simulatedSeeds)
                ]
            )
            for i, seed in enumerate(simulatedSeeds):
                environment.log(
                    f"    {row} {config.frontEndTag(frontEnd)} {split} seed {seed}: "
                    f"{statistics[i]['rate_hz']:.2f} Hz, {informationOfLiquid[i]}, {seconds:.0f} s"
                )
                if keepLiquid:
                    self.saveLiquid(liquids[i], self.liquidPath(row, frontEnd, split, seed))
                if isFinal:
                    environment.saveJSON(statistics[i], self.statsPath(row, frontEnd, seed))
                    for setName in ("DS1", "DS2"):
                        environment.saveNPY(self.statePath(row, frontEnd, seed, setName), windowCountsOfSet[setName][i])
                else:
                    environment.saveNPY(
                        self.crossValidationStatePath(row, frontEnd, seed, split),
                        windowCountsOfSet["DS1"][i]
                    )
            del windowCountsOfSet
        for seed in neededSeeds:
            self.fitFromStates(job, row, frontEnd, split, seed, configurations)
        self.context.fitPool.close(job, self.unitCheck(row, frontEnd, split, configurations))

    def perBeatLiquids(self, row, frontEnd, split, seeds, normalisedDS1):
        """(liquids, g, input size, information) of a per-beat row: B1 the liquid of [1] (A_in from the split's
        training beats), B2 its control; Q1 Maass's liquid of the seed with the encoding's input channels (M1's
        network) at its front end's calibrated g and input size, Q2 Q1's saved liquid without loops."""
        if row in ("Q1", "Q2"):
            calibration = self.requiredJSON(self.calibrationPath(frontEnd))
            gains = [float(calibration["g"][str(seed)]) for seed in seeds]
            inputSizes = [float(calibration["input_scale"])] * len(seeds)
            liquids = [
                construction.maassLiquid(seed, config.INPUT_CHANNELS_OF_ENCODING[frontEnd[2]]) if row == "Q1"
                else self.controlOf(row, frontEnd, split, seed) for seed in seeds
            ]
            return liquids, gains, inputSizes, [
                {"g": gain, "input_size": inputSize} for gain,
                inputSize in zip(gains, inputSizes)
            ]
        if row == "B1":
            inputActivity = self.inputActivity(normalisedDS1, frontEnd, split)
            liquids = [
                construction.paperLiquid(
                    self.context.authorsCode,
                    config.INPUT_CHANNELS_OF_ENCODING[frontEnd[2]],
                    inputActivity,
                    seed
                )
                for seed in seeds
            ]
        else:
            liquids = [self.controlOf(row, frontEnd, split, seed) for seed in seeds]
        ones = [1.0] * len(seeds)
        return liquids, ones, ones, [
            {
                "A_in": liquid.metadata.get("inputActivity"),
                "mu_in": liquid.metadata.get("inputWeightMean")
            } for liquid in liquids
        ]

    def fitFromStates(self, job, row, frontEnd, split, seed, configurations):
        if split == "final":
            featuresDS1, featuresDS2 = (
                numpy.load(self.statePath(row, frontEnd, seed, setName), mmap_mode = "r") for setName in ("DS1", "DS2")
            )
            self.submitFits(job, row, frontEnd, seed, "DS1", configurations, featuresDS1, featuresDS2)
        else:
            statePath = self.crossValidationStatePath(row, frontEnd, seed, split)

            def removeState(path = statePath):
                if os.path.exists(path):
                    os.remove(path)
            self.submitFits(
                job,
                row,
                frontEnd,
                seed,
                split,
                configurations,
                numpy.load(statePath, mmap_mode = "r"),
                None,
                after = removeState
            )

    def stackGroups(self, liquids, row):
        """Seeds side by side (stacked) or one at a time (STACK_SEEDS; "AUTO": the benchmark's choice on this
        machine)."""
        stackSeeds, _ = self.context.streamingSwitches(row, None)
        return [list(range(len(liquids)))] if stackSeeds else [[i] for i in range(len(liquids))]

    # ---------------------------------------------------------------- P1, P2, M1, M2: streaming
    def streamLiquids(self, row, frontEnd, split, seeds):
        """(liquids, g, input size, information per liquid) of a streaming row on a split."""
        if row in ("M1", "M2"):                             # (Q1 and Q2 are per beat: perBeatLiquids)
            calibration = self.requiredJSON(self.calibrationPath(frontEnd))
            gains = [float(calibration["g"][str(seed)]) for seed in seeds]
            inputSize = float(calibration["input_scale"])
            liquids = [
                construction.maassLiquid(seed) if row == "M1" else self.controlOf(row, frontEnd, split, seed)
                for seed in seeds
            ]
            return liquids, gains, [inputSize] * len(seeds), [{"g": gain, "input_size": inputSize} for gain in gains]
        if row == "P1":
            normalisedDS1, _, _ = self.normalised(frontEnd[0], "robust", split)
            inputActivity = self.inputActivity(normalisedDS1, frontEnd, split)
            liquids = [
                construction.paperLiquid(
                    self.context.authorsCode,
                    config.MULTITHRESHOLD_LEVELS,
                    inputActivity,
                    seed
                ) for seed in seeds
            ]
        else:
            liquids = [self.controlOf(row, frontEnd, split, seed) for seed in seeds]
        return liquids, [1.0] * len(seeds), [1.0] * len(seeds), [
            {"A_in": liquid.metadata.get("inputActivity"), "mu_in": liquid.metadata.get("inputWeightMean")}
            for liquid in liquids
        ]

    def streams(self, filterName, split, setNames, pieces = 1, warmupSeconds = 0.0, seconds = None):
        """The normalised records of the sets (robust, the split's percentiles) and their streams: per stream its
        record (index into the signals), set, offset, length, beat rows (data order) and their window starts
        (R - 288)."""
        _, _, percentiles = self.normalised(filterName, "robust", split)
        signals, streams = [], []
        for setName in setNames:
            beats = self.heartbeatData.beatsOfSet[setName]
            for record in self.heartbeatData.recordsOfSet[setName]:
                signal = (
                    self.heartbeatData.filteredSignals[filterName][record] if seconds is None
                    else self.heartbeatData.filteredSignals[filterName][record][:int(seconds * config.SAMPLING_RATE)]
                )
                rows = numpy.flatnonzero(beats["record"] == record)
                windowStarts = beats["rPeak"][rows].astype(numpy.int64) - config.HALF_SEGMENT
                keep = (
                    numpy.ones(len(windowStarts), bool) if seconds is None
                    else windowStarts + config.SEGMENT_LENGTH <= len(signal)
                )                    # (benchmark: cut)
                rows, windowStarts = rows[keep], windowStarts[keep]
                order = numpy.argsort(windowStarts, kind = "stable")
                rows, windowStarts = rows[order], windowStarts[order]
                recordIndex = len(signals)
                signals.append(normalisation.normalise(self.context.authorsCode, signal, "robust", percentiles))
                for stream in simulate.planStreams(
                    len(signal),
                    windowStarts,
                    pieces,
                    int(round(warmupSeconds * config.SAMPLING_RATE))
                ):
                    stream.update(
                        recordIndex = recordIndex,
                        setName = setName,
                        record = record,
                        rows = rows[stream["beatIndices"]]
                    )
                    streams.append(stream)
        return signals, streams

    def runLiquidsStreaming(
        self,
        liquids,
        gains,
        inputSizes,
        filterName,
        split,
        setNames,
        sink,
        pieces = 1,
        warmupSeconds = 0.0,
        stackSeeds = True,
        seconds = None
    ):
        """Stream the records of the sets through the liquids (stacked or one at a time); sink(liquid index, set,
        rows, window counts (K, 32 N)). Returns spikes per liquid and neuron over the DS1 streams' own steps, those
        steps, the seconds taken and the number of streams."""
        signals, streams = self.streams(filterName, split, setNames, pieces, warmupSeconds, seconds)
        streamEncoder = StreamEncoder(
            signals,
            [stream["recordIndex"] for stream in streams],
            [stream["offset"] for stream in streams],
            self.context.device
        )
        groups = [list(range(len(liquids)))] if stackSeeds else [[i] for i in range(len(liquids))]
        spikes = numpy.zeros((len(liquids), liquids[0].neuronCount))
        isDS1Stream = numpy.array([stream["setName"] == "DS1" for stream in streams])
        startTime = time.time()
        for group in groups:
            simulator = simulate.makeSimulator(
                [liquids[i] for i in group],
                self.context.device,
                gains = [gains[i] for i in group],
                inputSizes = [inputSizes[i] for i in group],
                subSteps = self.settings.subSteps
            )

            def streamSink(streamIndex, beatIndices, windowCounts, group = group):
                stream = streams[streamIndex]
                for iStacked, iLiquid in enumerate(group):
                    sink(
                        iLiquid,
                        stream["setName"],
                        stream["rows"][beatIndices],
                        windowCounts[iStacked].reshape(len(beatIndices), -1)
                    )
            blockLength = max(
                config.WINDOW_SPAN,
                min(
                    self.settings.streamBlockSteps,
                    (2 ** 28) // max(1, len(streams) * len(group) * simulator.neuronCount)
                )
            )
            streamSpikes, _ = simulate.runStreams(simulator, streamEncoder, streams, blockLength, streamSink)
            spikes[group] = streamSpikes[:, isDS1Stream].sum(1)
            del simulator
        steps = int(
            numpy.sum([stream["ownTo"] - stream["ownFrom"] for stream, isDS1 in zip(streams, isDS1Stream) if isDS1])
        )
        return spikes, steps, time.time() - startTime, len(streams)

    def runStream(self, row, frontEnd, split):
        job = f"{row}/{config.frontEndTag(frontEnd)}/{split}"
        configurations = config.configurationsAt(self.configurationsOf(row, split), frontEnd)
        isFinal, training = split == "final", ("DS1" if split == "final" else split)
        resultStore = self.context.resultStore
        keepLiquid = self.keepsLiquid(row, split)
        neededSeeds = [
            seed for seed in self.settings.seeds
            if not all(
                resultStore.fitDone(resultStore.fitIdentifier(row, configuration, seed, training))
                for configuration in configurations
            )
            or (
                isFinal and not all(
                    os.path.exists(self.statePath(row, frontEnd, seed, setName)) for setName in ("DS1", "DS2")
                )
            )
            or (keepLiquid and not os.path.exists(self.liquidPath(row, frontEnd, split, seed)))
        ]
        simulatedSeeds = [seed for seed in neededSeeds if self.mustSimulate(row, frontEnd, split, seed, keepLiquid)]
        if simulatedSeeds:
            liquids, gains, inputSizes, informationOfLiquid = self.streamLiquids(row, frontEnd, split, simulatedSeeds)
            setNames = ("DS1", "DS2") if isFinal else ("DS1",)
            stackSeeds, (pieces, warmupSeconds) = self.context.streamingSwitches(row, frontEnd[0])
            pathOfOutput = {
                (i, setName): (
                    self.statePath(row, frontEnd, seed, setName) if isFinal
                    else self.crossValidationStatePath(row, frontEnd, seed, split)
                )
                for i,
                seed in enumerate(simulatedSeeds) for setName in setNames
            }
            arrayOfOutput = {
                outputKey: numpy.lib.format.open_memmap(
                    path + ".tmp.npy",
                    mode = "w+",
                    dtype = numpy.uint8,
                    shape = (
                        len(self.heartbeatData.beatsOfSet[outputKey[1]]["label"]),
                        config.WINDOW_COUNT * liquids[0].neuronCount
                    )
                )
                for outputKey,
                path in pathOfOutput.items()
            }
            filledOfOutput = {outputKey: numpy.zeros(len(array), bool) for outputKey, array in arrayOfOutput.items()}

            def sink(liquidIndex, setName, rows, windowCounts):
                arrayOfOutput[(liquidIndex, setName)][rows] = windowCounts
                filledOfOutput[(liquidIndex, setName)][rows] = True
            environment.log(
                f"    {row} {config.frontEndTag(frontEnd)} {split}: seeds {simulatedSeeds}, stacked "
                f"{stackSeeds and len(simulatedSeeds) > 1}, pieces {pieces}"
            )
            spikes, steps, seconds, streamCount = self.runLiquidsStreaming(
                liquids,
                gains,
                inputSizes,
                frontEnd[0],
                split,
                setNames,
                sink,
                pieces,
                warmupSeconds,
                stackSeeds
            )
            self.context.timings.setdefault(f"{row}_stream", []).append(
                {
                    "front_end": config.frontEndTag(frontEnd),
                    "split": split,
                    "seeds": simulatedSeeds,
                    "stacked": stackSeeds,
                    "pieces": pieces,
                    "seconds": seconds
                }
            )
            statistics = self.firingStats(
                liquids,
                spikes,
                steps / config.SAMPLING_RATE,
                [
                    {
                        "split": split,
                        "seed": seed,
                        "front_end": config.frontEndTag(frontEnd),
                        **informationOfLiquid[i],
                        "pieces": pieces,
                        "warmup_s": warmupSeconds,
                        "stacked_with": len(simulatedSeeds) if stackSeeds else 1
                    }
                    for i,
                    seed in enumerate(simulatedSeeds)
                ]
            )
            for i, seed in enumerate(simulatedSeeds):
                environment.log(
                    f"    {row} {config.frontEndTag(frontEnd)} {split} seed {seed}: "
                    f"{statistics[i]['rate_hz']:.2f} Hz on DS1, silent {statistics[i]['silent_share']:.2f}, "
                    f"{seconds:.0f} s"
                )
                if keepLiquid:
                    self.saveLiquid(liquids[i], self.liquidPath(row, frontEnd, split, seed))
                if isFinal:
                    environment.saveJSON(statistics[i], self.statsPath(row, frontEnd, seed))
            for outputKey, array in arrayOfOutput.items():
                if not filledOfOutput[outputKey].all():
                    raise RuntimeError(
                        f"{pathOfOutput[outputKey]}: {int((~filledOfOutput[outputKey]).sum())} beats "
                        "were not written"
                    )
                array.flush()
            arrayOfOutput.clear()
            for path in pathOfOutput.values():                # the states last: their presence marks a pass finished
                os.replace(path + ".tmp.npy", path)
        for seed in neededSeeds:
            if isFinal:
                self.ensureActivity(row, frontEnd, seed)
            self.fitFromStates(job, row, frontEnd, split, seed, configurations)
        self.context.fitPool.close(job, self.unitCheck(row, frontEnd, split, configurations))

    def ensureActivity(self, row, frontEnd, seed):
        """Each beat's total spike count over its 32 windows (3.8), DS1 and DS2, from the states."""
        path = self.activityPath(row, frontEnd, seed)
        if os.path.exists(path):
            return
        activityOfSet = {}
        for setName in ("DS1", "DS2"):
            states = numpy.load(self.statePath(row, frontEnd, seed, setName), mmap_mode = "r")
            activityOfSet[setName] = numpy.concatenate(
                [numpy.asarray(states[i:i + 4096]).sum(1, dtype = numpy.int64) for i in range(0, len(states), 4096)]
            ).astype(numpy.int32)
        environment.saveNPZ(path, **activityOfSet)

    # ---------------------------------------------------------------- picks (3.7)
    def computePicks(self, row):
        resultStore = self.context.resultStore
        configurations = list(self.gridOfRow[row])
        splits = self.settings.splitNames[1:]
        macroF1 = numpy.zeros((len(splits), len(configurations)))
        svebF1 = numpy.zeros((len(splits), len(configurations)))
        for iSplit, split in enumerate(splits):
            for iConfiguration, configuration in enumerate(configurations):
                fitJSONPaths = [
                    resultStore.fitPaths(resultStore.fitIdentifier(row, configuration, seed, split))[0]
                    for seed in self.seedsOf(row)
                ]
                measuresOfSeeds = [self.requiredJSON(path)["metrics"] for path in fitJSONPaths]
                macroF1[iSplit, iConfiguration] = numpy.mean([measures["macro_f1"] for measures in measuresOfSeeds])
                svebF1[iSplit, iConfiguration] = numpy.mean([measures["f1_SVEB"] for measures in measuresOfSeeds])
        pickA, pickB, table = plan.pickFromTable(configurations, macroF1, svebF1)
        environment.saveJSON(
            {
                "row": row,
                "pick_a_friedman": pickA,
                "pick_b_sveb": pickB,
                "configs": sorted({pickA, pickB}),
                "cv_runs": splits,
                "seeds": list(self.seedsOf(row)),
                "table": table,
                "per_run_macro_f1": macroF1.round(10).tolist(),
                "per_run_f1_SVEB": svebF1.round(10).tolist()
            },
            self.picksPath(row)
        )
        environment.log(
            f"picks of {row}: (a) Friedman rank -> configuration {pickA}, (b) SVEB F1 -> configuration " f"{pickB}"
        )

    # ---------------------------------------------------------------- refits on the saved DS1 -> DS2 states (3.8)
    def runRefit(self, row, frontEnd, variant):
        """The readouts of the picks at the front end refitted on DS1 without its first k s (from<k>s) or without
        record 201 (no201), on the final split's saved states."""
        job = f"refit/{row}/{config.frontEndTag(frontEnd)}/{variant}"
        training = f"DS1-{variant}"
        configurations = config.configurationsAt(self.configurationsOf(row, "final"), frontEnd)
        for seed in self.seedsOf(row):
            if row == "A1":
                normalisedDS1, normalisedDS2, _ = self.normalised(frontEnd[0], frontEnd[1], "final")
                featuresDS1 = self.encoderCounts(normalisedDS1, frontEnd, "final", "DS1")
                featuresDS2 = self.encoderCounts(normalisedDS2, frontEnd, "final", "DS2")
            else:
                featuresDS1, featuresDS2 = (
                    numpy.load(self.statePath(row, frontEnd, seed, setName), mmap_mode = "r")
                    for setName in ("DS1", "DS2")
                )
            self.submitFits(job, row, frontEnd, seed, training, configurations, featuresDS1, featuresDS2)
        self.context.fitPool.close(
            job,
            lambda: ((True, "") if self.fitsDone(row, configurations, training) else (False, "missing fits"))
        )

    # ---------------------------------------------------------------- Maass's calibration, memory test, forgetting
    def calibrationBeats(self, frontEnd):
        """The front end's DS1 beats (robust: all DS1's percentiles), encoded on the CPU; labels unused. Rate coding
        draws its spikes with a seed from the front end and the rows, so the same rows always get the same spikes."""
        normalisedDS1, _, _ = self.normalised(frontEnd[0], frontEnd[1], "final")

        def spikesOf(rows):
            rows = numpy.asarray(rows)
            if frontEnd[2] == "rate":
                torch.manual_seed(utilities.seedOf(config.frontEndTag(frontEnd), "calibration", rows.tolist()))
            return encode.encode(
                self.context.authorsCode,
                normalisedDS1[rows],
                frontEnd[2],
                torch.device("cpu")
            ).numpy()
        return spikesOf

    def runCalibration(self, frontEnd):
        startTime, frontEndTag = time.time(), config.frontEndTag(frontEnd)
        normalisedDS1, _, percentiles = self.normalised(frontEnd[0], frontEnd[1], "final")
        calibration = calibrate.calibrate(
            self.calibrationBeats(frontEnd),
            len(normalisedDS1),
            config.INPUT_CHANNELS_OF_ENCODING[frontEnd[2]],
            self.settings,
            self.context.device
        )
        calibration.update(
            front_end = frontEndTag,
            percentiles = list(percentiles) if percentiles else None,
            seconds = time.time() - startTime
        )
        environment.saveJSON(calibration, self.calibrationPath(frontEnd))
        environment.log(
            f"Maass's calibration ({frontEndTag}): input size {calibration['input_scale']:.4g} (input neurons "
            f"{calibration['input_neuron_rate_hz']:.2f} Hz, Maass's "
            f"{calibration['input_neuron_rate_maass_hz']:.2f} Hz), g {calibration['best_g']:.4g} best, "
            f"{list(calibration['g'].values())[0]:.4g} chosen ({time.time() - startTime:.0f} s)"
        )
        self.context.fitPool.close(f"cal/{frontEndTag}")

    def runMemoryTest(self, frontEnd):
        """The memory test at Maass's scaling and at M1's settings at one of M1's picked front ends."""
        frontEndTag = config.frontEndTag(frontEnd)
        calibration = self.requiredJSON(self.calibrationPath(frontEnd))
        m1Rates = {
            str(seed): self.requiredJSON(self.statsPath("M1", frontEnd, seed))["rate_hz"]
            for seed in self.settings.seeds
        }
        result = calibrate.memoryTest(calibration, m1Rates, self.settings, self.context.device)
        environment.saveJSON(
            {**result, "front_end": frontEndTag},
            self.path("liquids", f"memory_test__{frontEndTag}.json")
        )
        self.context.fitPool.close(f"memtest/{frontEndTag}")

    def runForgettingTime(self, frontEnd):
        """M1's forgetting time (3.11.1) at one of M1's picked front ends."""
        frontEndTag = config.frontEndTag(frontEnd)
        calibration = self.requiredJSON(self.calibrationPath(frontEnd))
        _, _, percentiles = self.normalised(frontEnd[0], "robust", "final")
        signals = [
            normalisation.normalise(
                self.context.authorsCode,
                self.heartbeatData.filteredSignals[frontEnd[0]][record],
                "robust",
                percentiles
            )
            for record in self.heartbeatData.recordsOfSet["DS1"]
        ]
        liquids = [construction.maassLiquid(seed) for seed in self.settings.seeds]
        settings = self.settings
        if settings.smoke:                                  # SMOKE's short records: one start, a quarter each side
            seconds = int(self.heartbeatData.smokeSeconds)
            settings = dataclasses.replace(
                settings,
                forgettingTime = {
                    "startSeconds": (seconds // 2,),
                    "warmSeconds": max(1, seconds // 4),
                    "testSeconds": max(1, seconds // 4)
                }
            )
        result = calibrate.forgettingTime(
            liquids,
            [float(calibration["g"][str(seed)]) for seed in self.settings.seeds],
            float(calibration["input_scale"]),
            signals,
            settings,
            self.context.device
        )
        environment.saveJSON(
            {**result, "front_end": frontEndTag, "records": self.heartbeatData.recordsOfSet["DS1"]},
            self.path("liquids", f"forgetting_time__{frontEndTag}.json")
        )
        self.context.fitPool.close(f"forget/{frontEndTag}")

    # ---------------------------------------------------------------- the plan
    def unitNeeds(self, row, frontEnd, split):
        """What a unit waits for: its front end's calibration (Maass's rows); a stage-1 row's final split, the row's
        picks; a control, its parent's picks and the parent's unit whose liquid it takes (M1's and Q1's final one)."""
        frontEndTag = config.frontEndTag(frontEnd)
        needs = [f"cal/{frontEndTag}"] if row in config.MAASS_ROWS else []
        if row in config.PARENT_OF_ROW:
            parent = config.PARENT_OF_ROW[row]
            parentSplit = "final" if parent in config.SEED_ONLY_LIQUID_ROWS else split
            needs += [f"pick/{parent}", f"{parent}/{frontEndTag}/{parentSplit}"]
        elif split == "final":
            needs.append(f"pick/{row}")
        return needs

    def unitFunction(self, row, frontEnd, split):
        if row == "A1":
            return lambda: self.runA1(frontEnd, split)
        if row in ("B1", "B2", "Q1", "Q2"):
            return lambda: self.runPerBeat(row, frontEnd, split)
        return lambda: self.runStream(row, frontEnd, split)

    def unitJob(self, row, frontEnd, split, share):
        """A unit's job; lower priority numbers run first: A1 after the liquids' CV units, the controls after both,
        a final split after the CV splits."""
        priority = (3.0 if row == "A1" else 2.0 if row in self.gridOfRow else 4.0) + (0.5 if split == "final" else 0.0)
        return Job(
            f"{row}/{config.frontEndTag(frontEnd)}/{split}",
            share,
            priority,
            self.unitFunction(row, frontEnd, split),
            needs = self.unitNeeds(row, frontEnd, split)
        )

    def jobs(self):
        """The jobs of the plan as the files on disk stand. The calibrations and the stage-1 units on the CV splits are
        known from the start; the units at the picks (a stage-1 row's final split, a control's every split), the
        refits, the memory test and the forgetting time once the pick they depend on is done, a stand-in in their
        place until then. The units known from the start, and those at each row's picks, are each a group shared out
        among the machines by cost, largest first: a unit's share depends only on its own group, so it stays the same
        whichever other picks are done on a machine."""
        resultStore, settings = self.context.resultStore, self.settings
        unitCost = lambda row, split: plan.RELATIVE_GPU_COST_OF_ROW[row] * (2.0 if split == "final" else 1.0)
        splits, crossValidationSplits = settings.splitNames, settings.splitNames[1:]
        isPicked = lambda row: resultStore.isDone(f"pick/{self.pickedRowOf(row)}")
        splitsAtPicks = lambda row: ("final",) if row in self.gridOfRow else splits
        startUnits = [
            (plan.RELATIVE_GPU_COST_OF_CALIBRATION, ("cal", frontEnd, None)) for frontEnd in self.calibrationFrontEnds()
        ] + [
            (unitCost(row, split), (row, frontEnd, split)) for row in config.STAGE1_ROWS
            for frontEnd in config.frontEndsOf(self.gridOfRow[row]) for split in crossValidationSplits
        ]
        shareOfUnit = scheduling.longestFirstShares(startUnits, settings.shareCount)
        for pickedRow in config.STAGE1_ROWS:
            if isPicked(pickedRow):
                unitsAtPicks = [
                    (unitCost(row, split), (row, frontEnd, split)) for row in config.ROWS
                    if self.pickedRowOf(row) == pickedRow for frontEnd in config.frontEndsOf(self.picks(pickedRow))
                    for split in splitsAtPicks(row)
                ]
                shareOfUnit.update(scheduling.longestFirstShares(unitsAtPicks, settings.shareCount))
        standIn = lambda label, pickedRow: Job(
            f"{label}(at {pickedRow}'s picks)",
            "ANY",
            9.0,
            None,
            needs = [f"pick/{pickedRow}"]
        )
        jobs = []
        for frontEnd in self.calibrationFrontEnds():
            jobs.append(
                Job(
                    f"cal/{config.frontEndTag(frontEnd)}",
                    shareOfUnit[("cal", frontEnd, None)],
                    1.0,
                    (lambda calibrated = frontEnd: self.runCalibration(calibrated))
                )
            )
        for row in config.STAGE1_ROWS:
            for frontEnd in config.frontEndsOf(self.gridOfRow[row]):
                for split in crossValidationSplits:
                    jobs.append(self.unitJob(row, frontEnd, split, shareOfUnit[(row, frontEnd, split)]))
            jobs.append(
                Job(
                    f"pick/{row}",
                    "ANY",
                    0.0,
                    (
                        lambda pickedRow = row: (
                            self.computePicks(pickedRow),
                            self.context.fitPool.close(f"pick/{pickedRow}")
                        )
                    ),
                    needs = [
                        f"{row}/{config.frontEndTag(frontEnd)}/{split}"
                        for frontEnd in config.frontEndsOf(self.gridOfRow[row]) for split in crossValidationSplits
                    ],
                    usesGPU = False
                )
            )
        for row in config.ROWS:
            pickedRow = self.pickedRowOf(row)
            if not isPicked(row):
                jobs.append(standIn(f"{row}/final " if row in self.gridOfRow else f"{row}/", pickedRow))
                continue
            for frontEnd in config.frontEndsOf(self.picks(pickedRow)):
                for split in splitsAtPicks(row):
                    jobs.append(self.unitJob(row, frontEnd, split, shareOfUnit[(row, frontEnd, split)]))
        for row in config.ROWS:
            pickedRow = self.pickedRowOf(row)
            for variant in self.refitVariantsOfRow.get(row, []) + ["no201"]:
                if not isPicked(row):
                    jobs.append(standIn(f"refit/{row}/{variant} ", pickedRow))
                    continue
                for frontEnd in config.frontEndsOf(self.picks(pickedRow)):
                    frontEndTag = config.frontEndTag(frontEnd)
                    jobs.append(
                        Job(
                            f"refit/{row}/{frontEndTag}/{variant}",
                            shareOfUnit[(row, frontEnd, "final")],
                            0.5,
                            (
                                lambda refitRow = row, refitFrontEnd = frontEnd, refitVariant = variant:
                                self.runRefit(refitRow, refitFrontEnd, refitVariant)
                            ),
                            needs = [f"{row}/{frontEndTag}/final"],
                            needsFiles = [] if row == "A1" else [
                                self.statePath(row, frontEnd, seed, setName) for seed in settings.seeds
                                for setName in ("DS1", "DS2")
                            ],
                            usesGPU = False
                        )
                    )
        if not isPicked("M1"):
            jobs += [standIn("memtest/", "M1"), standIn("forget/", "M1")]
        else:
            for frontEnd in config.frontEndsOf(self.picks("M1")):
                frontEndTag, share = config.frontEndTag(frontEnd), shareOfUnit[("M1", frontEnd, "final")]
                jobs.append(
                    Job(
                        f"memtest/{frontEndTag}",
                        share,
                        6.0,
                        (lambda tested = frontEnd: self.runMemoryTest(tested)),
                        needs = [f"cal/{frontEndTag}", f"M1/{frontEndTag}/final"]
                    )
                )
                jobs.append(
                    Job(
                        f"forget/{frontEndTag}",
                        share,
                        6.5,
                        (lambda tested = frontEnd: self.runForgettingTime(tested)),
                        needs = [f"cal/{frontEndTag}"]
                    )
                )
        return jobs
