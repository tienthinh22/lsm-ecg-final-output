"""LSM-ECG: the thesis's pipeline. The notebook sets its constants and calls run(); see the README for the files."""
import time

import torch

from lsm_ecg import benchmark
from lsm_ecg.checks import checks
from lsm_ecg.config.settings import Settings
from lsm_ecg.environment import environment
from lsm_ecg.export import export
from lsm_ecg.export.exporter import Exporter
from lsm_ecg.jobs import scheduling
from lsm_ecg.session import workers
from lsm_ecg.session.context import Context


def gpuIndices(settings):
    """The devices the jobs run on, one process each: GPU numbers, or "cpu". GPU = "ALL": every GPU (the CPU if there
    is none); "CPUn": n processes on the CPU; a list: those GPUs, each of which must exist on this machine."""
    gpuCount = torch.cuda.device_count() if torch.cuda.is_available() else 0
    if (settings.gpu == "ALL"):
        return list(range(gpuCount)) if gpuCount else ["cpu"]
    if (isinstance(settings.gpu, str)):                     # "CPUn" (checked by Settings)
        return ["cpu"] * int(settings.gpu[3:])
    missing = [gpu for gpu in settings.gpu if gpu != "cpu" and gpu >= gpuCount]
    if (missing):
        raise ValueError(f"GPU = {settings.gpu!r}: this machine has no GPU {missing} (its GPUs: {list(range(gpuCount))})")
    return list(settings.gpu)


def saveTimings(context):
    environment.saveJSON(
        {
            "session": context.tag,
            "share": context.settings.share,
            "worker": context.settings.workerIndex,
            "mode": context.settings.mode,
            "times": context.timings,
            "session_hours": (time.time() - environment.SESSION_START) / 3600
        },
        context.settings.path("benchmark", f"timings_{context.settings.workerTag}_{context.tag}.json")
    )


def run(constants):
    """The session: the notebook's constants (a dict, e.g. globals()). Merge mode: combine, export, nothing else.
    SMOKE: every calibrations, the checks, and every job on short records. BENCHMARK: every calibrations, the checks, and the
    benchmark. FULL: the cheap checks, every job of this share that can run, the export. Last, once every
    job of the whole plan is done: the download copy."""
    settings = Settings.fromConstants(constants)
    context = Context(settings)
    gpus = gpuIndices(settings)
    useWorkers = (
        not (len(gpus) == 1 and gpus[0] == (0 if context.device.type == "cuda" else "cpu"))
        and settings.mode != "BENCHMARK" and not settings.mergeDirectories
    )
    environment.log(
        f"MODE {settings.mode}, SHARE {settings.share}, seeds {list(settings.seeds)}, "
        f"{len(settings.perBeatConfigurations)} per-beat configurations, "
        f"{len(settings.crossValidationSplits)} CV runs, {context.device} "
        f"({context.information.get('gpu', 'CPU')}), work dir {settings.workDirectory}"
        + (f", workers on {gpus}" if useWorkers else "")
    )
    environment.saveJSON(
        {
            **context.information,
            "mode": settings.mode,
            "share": settings.share,
            "session": context.tag,
            "settings": settings.constants,
            "data_checks": context.heartbeatData.authorsChecks
        },
        settings.path("checks", f"env_{settings.shareTag}.json")
    )
    try:
        if settings.mergeDirectories:
            scheduling.mergeFrom(context, settings.mergeDirectories)
        else:
            if settings.selfTest:
                checks.selfTest(context)
            checks.fastPath(context)
            if settings.mode in ("SMOKE", "BENCHMARK"):
                environment.log("== Maass's calibration, every front end of M1 and Q1")
                scheduling.runJobs(
                    context,
                    context.workPlan.jobs,
                    only = lambda job: job.identifier.startswith("cal/"),
                    anyShare = True
                )
                checks.runAll(context, full = True)
            if settings.mode == "BENCHMARK":
                environment.log("== benchmark")
                benchmark.run(context)
            if settings.mode == "FULL":
                checks.runAll(context, full = False)
            if settings.mode in ("SMOKE", "FULL"):
                environment.log("== the jobs")
                if useWorkers:
                    context.claims.releaseAll()
                    environment.log(f"workers done: {workers.runWorkers(context, gpus)}")
                else:
                    environment.log(f"jobs run this session: {scheduling.runJobs(context, context.workPlan.jobs)}")
            saveTimings(context)
        Exporter(context).run()
        export.downloadCopy(context)
    finally:
        context.claims.releaseAll()
    environment.log(f"results: {settings.path('export')}")
    return context
