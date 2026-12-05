"""M1 at configuration 11 only, with the current code: Maass's liquid streamed, its readout trained on all of DS1
and tested on DS2, the same model as the old stream run's M1 (output-stream, on the P40). It runs in a folder of its
own, which must never be merged into the run, and prints the new DS2 scores next to the old ones.

Put it next to build.ipynb and run it on the P40:  cd ~/lsm_ecg/src && python m1_check.py"""
import json
import os
import re
import shutil
import sys

CODE_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
NOTEBOOK_PATH = os.path.join(CODE_DIRECTORY, "build.ipynb")
MACHINE = "RTX3090_1"                                     # its entry in the notebook: data folder, CPU, RAM, GPU
BENCHMARK_DIRECTORY = "~/lsm_ecg/output"            # the BENCHMARK folder: the calibration the run uses
WORK_DIRECTORY = "~/lsm_ecg/m1_check"               # this check's own folder: never merge it into the run
FRONT_END = "morph-robust-multi"                    # configuration 11's front end
CONFIGURATION = 11                                  # morph -> robust -> multi-threshold -> SVM
OLD_DS2 = {                                         # the old stream run's M1 at configuration 11 on DS2:
    2026: (0.669682, 0.155352, 0.886382),           # macro F1, SVEB F1, VEB F1
    69: (0.679097, 0.164910, 0.905193),
    420: (0.673809, 0.158702, 0.898224)
}


def notebookConstants(machine):
    """The constants of build.ipynb's first code cell, as the notebook sets them on that machine."""
    with open(NOTEBOOK_PATH) as file:
        notebook = json.load(file)
    source = next("".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code")
    source, count = re.subn(r"^MACHINE = .*$", f'MACHINE = "{machine}"', source, count = 1, flags = re.MULTILINE)
    if count != 1:
        raise RuntimeError(f"no MACHINE line in the first code cell of {NOTEBOOK_PATH}")
    constants = {}
    exec(source, constants)
    return constants


def main(overrides = None, benchmarkDirectory = BENCHMARK_DIRECTORY):
    os.chdir(CODE_DIRECTORY)                        # the notebook's CODE_DIRECTORY "." is the code folder
    constants = notebookConstants(MACHINE)          # also sets the GPU the process sees, before torch is imported
    constants.update(
        {
            "WORK_DIRECTORY": WORK_DIRECTORY,
            "SESSION_BUDGET_HOUR": 240,             # the P40's entry says 0 (no GPU job), which would block this one
            "SHARE": "ALL",
            "MERGE_DIRECTORIES": [],
            "SELF_TEST": False,
            "DOWNLOAD_DIRECTORY": None
        }
    )
    constants.update(overrides or {})
    sys.path.insert(0, CODE_DIRECTORY)
    from lsm_ecg.config.settings import Settings
    from lsm_ecg.environment import environment
    from lsm_ecg.jobs import scheduling
    from lsm_ecg.session.context import Context

    settings = Settings.fromConstants(constants)
    benchmarkDirectory = os.path.expanduser(benchmarkDirectory)
    for relativePath in (os.path.join("liquids", f"maass_calibration__{FRONT_END}.json"), os.path.join("done", f"cal__{FRONT_END}.json")):
        source, target = os.path.join(benchmarkDirectory, relativePath), settings.path(relativePath)
        if not os.path.exists(source):
            sys.exit(f"{source} is missing: BENCHMARK_DIRECTORY must be the BENCHMARK folder")
        if not os.path.exists(target):
            os.makedirs(os.path.dirname(target), exist_ok = True)
            shutil.copy2(source, target)
    environment.saveJSON(
        {
            "row": "M1",
            "pick_a_friedman": CONFIGURATION,
            "pick_b_sveb": CONFIGURATION,
            "configs": [CONFIGURATION],
            "note": "set by m1_check.py, not computed: the old run's configuration"
        },
        settings.path("picks", "M1.json")
    )
    context = Context(settings)
    context.resultStore.markDone("pick/M1", note = "set by m1_check.py")
    jobIdentifier = f"M1/{FRONT_END}/final"
    environment.log(f"m1_check: {jobIdentifier} at configuration {CONFIGURATION} only, in {settings.workDirectory}")
    try:
        scheduling.runJobs(context, context.workPlan.jobs, only = lambda job: job.identifier == jobIdentifier, anyShare = True)
    finally:
        context.claims.releaseAll()
    if not context.resultStore.isDone(jobIdentifier):
        sys.exit(f"{jobIdentifier} did not finish: see the log in {settings.path('logs')}")

    print(f"\nM1, configuration {CONFIGURATION}, trained on DS1, tested on DS2 (new / old stream run)")
    print("seed | macro F1        | SVEB F1         | VEB F1")
    newScores, oldScores = [], []
    for seed in settings.seeds:
        fitPath, _ = context.resultStore.fitPaths(context.resultStore.fitIdentifier("M1", CONFIGURATION, seed, "DS1"))
        metrics = environment.loadJSON(fitPath)["metrics"]
        new = (metrics["macro_f1"], metrics["f1_SVEB"], metrics["f1_VEB"])
        old = OLD_DS2.get(int(seed))
        newScores.append(new)
        if old:
            oldScores.append(old)
        print(f"{seed} | " + " | ".join(f"{n:.3f} / " + (f"{o:.3f}" if old else "  -  ") + "  " for n, o in zip(new, old or new)))
    newMean = [sum(scores[i] for scores in newScores) / len(newScores) for i in range(3)]
    oldMean = [sum(scores[i] for scores in oldScores) / len(oldScores) for i in range(3)] if oldScores else None
    print("mean | " + " | ".join(f"{n:.3f} / " + (f"{o:.3f}" if oldMean else "  -  ") + "  " for n, o in zip(newMean, oldMean or newMean)))


if __name__ == "__main__":
    main()
