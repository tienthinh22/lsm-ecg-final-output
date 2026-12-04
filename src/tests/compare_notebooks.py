#!/usr/bin/env python3
"""Smoke-test the LSM-ECG final notebook on small mock MIT-BIH data, and cross-check it against another version.

    python compare_notebooks.py NEW.ipynb                      # one notebook: did it do everything?
    python compare_notebooks.py OLD.ipynb NEW.ipynb            # both, plus the cross-check between them
    python compare_notebooks.py --compare-only DIR_A [DIR_B]   # the same on output folders already made

Options
    --dir DIR            where the mock data, the runs and the report go (default ./compare_run)
    --gpus EXPR          the notebooks' GPU setting, as Python: "ALL" (default), "CPUn" or e.g. "[0]" or "[0, 1]"
    --record-seconds S   length of each mock record (default 150)
    --smoke-seconds S    the notebooks' SMOKE_SECONDS (default 60)
    --exact-rows A1      rows whose CV fits must be identical in both versions, rate-coded configurations aside
                         (default A1: no liquid, so only the data, the encoding and the readout; the final split's
                         robust normalisation and the rate encoder's seeds may differ between versions); "" for none
    --kernel NAME        Jupyter kernel to run the notebooks with (default python3)
    --skip-run           reuse the output folders already in DIR

Each notebook runs in SMOKE mode on mock data (44 synthetic records in MIT-BIH format, written by this script),
with SELF_TEST off, SHARE "ALL", stacking and chunking forced on, and the paths pointed into DIR, in its own
Jupyter kernel. The rebuild's settings have their own names (INPUT_DIRECTORY, ...); the old notebook's are the old
ones (INPUT_DIR, ...): each notebook gets its own.

1. The smoke check (each run): every job of its plan done; every output below present; every model row (A1, B1,
   B2, P1, P2, M1, M2, and Q1, Q2 in the rebuild) fitted; no check failed (the 32/64-bit check is a reported measurement,
   not pass / fail).
       done/  fits/  states/  liquids/<row>/<fe>/s<seed>_activity.npz and _stats.json
       liquids/maass_calibration__*.json  liquids/memory_test*.json  picks/  checks/check_ALL.json
       export/results.csv liquids.csv beats_DS1.csv beats_DS2.csv early_class_counts.csv early_activity.csv
              early_scores.csv
2. The cross-check (two runs, A the reference, B the new version):
   - B does everything A does: every job, fit and state file of A is in B (B's extra ones are reported), except
     what the rebuild does not make by design (reported): Maass's calibration and the memory test under their new
     names (per front end), and the final split (DS1 -> DS2) away from the picks;
   - identical where nothing should change: the beat tables (records, positions, labels, RR, positions in the
     record and in SVEB runs; columns only B has are reported), the early-beat class counts, and the CV fits of
     --exact-rows (rate-coded configurations aside);
   - reported, not failed: how far the liquid models are apart (fit metrics, firing rates, Maass's calibration,
     the memory test, the picks), with the larger differences flagged for a look.
Exit code 0 when the smoke checks and the required parts of the cross-check pass; report in DIR/report.md / .json.

Needs nbclient, nbformat and ipykernel next to what the notebooks need (wfdb, numpy, pandas, ...).
"""
import argparse
import glob
import json
import os
import shutil
import sys
import time

import nbformat
import numpy
import pandas
import wfdb
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

DS1 = "101,106,108,109,112,114,115,116,118,119,122,124,201,203,205,207,208,209,215,220,223,230".split(",")
DS2 = "100,103,105,111,113,117,121,123,200,202,210,212,213,214,219,221,222,228,231,232,233,234".split(",")
SAMPLING_RATE = 360
# The line before which the overrides go: the old notebook's "do not edit" part, or build.ipynb's code-path part (the
# overrides then come after everything the cell derives from MACHINES, and before CODE_DIRECTORY is put on the path).
CONSTANTS_ANCHORS = ("below: settings", "Get the source code")
VOLATILE_KEY_SET = {
    "session",
    "share",
    "machine",
    "gpu",
    "utc",
    "fit_seconds",
    "notebook_build",
    "seconds",
    "simulation_seconds",
    "benchmark_seconds",
    "stacked_with",
    "pieces",
    "warmup_s",
    "worker",
    "device",
    "traceback"
}


# ---------------------------------------------------------------- mock MIT-BIH data
def gaussian(times, centre, width):
    return numpy.exp(-0.5 * ((times - centre) / width) ** 2)


def beatWave(kind, times):
    """One beat's shape around its R peak (times in seconds from R), in mV."""
    if kind == "V":       # no P wave, wide QRS, inverted T
        return 1.2 * gaussian(times, 0, 0.03) - 0.6 * gaussian(times, 0.07, 0.03) - 0.35 * gaussian(times, 0.30, 0.06)
    pWave = -0.10 * gaussian(times, -0.14, 0.025) if kind == "A" else 0.12 * gaussian(times, -0.18, 0.025)
    rAmplitude = 0.95 if kind == "A" else 1.0
    return (
        pWave - 0.08 * gaussian(times, -0.035, 0.008) + rAmplitude * gaussian(times, 0, 0.011)
        - 0.22 * gaussian(times, 0.035, 0.010) + 0.28 * gaussian(times, 0.26, 0.045)
    )


def beatTimes(record, seconds, generator):
    """R-peak times (s) and labels: mostly normal, early SVEB (A), early VEB (V) with a pause after; record 232 has
    a slow rhythm with runs of SVEB beats, as the real one does. Every record has an A and a V in its first 15 s."""
    slow = record == "232"
    rrInterval = 1.05 if slow else generator.uniform(0.7, 1.0)
    time, rPeakTimes, symbols, i = generator.uniform(0.9, 1.3), [], [], 0
    while time < seconds - 1.0:
        if slow and i not in (5, 9) and generator.random() < 0.15:   # a run of 2-7 SVEB beats, then a pause
            for _ in range(int(generator.integers(2, 8))):
                rPeakTimes.append(time)
                symbols.append("A")
                time += 0.73
            time += 1.9 - 0.73
            i += 1
            continue
        kind = "A" if i == 5 else "V" if i == 9 else generator.choice(["N", "A", "V"], p = [0.86, 0.07, 0.07])
        if kind == "A":
            time -= 0.35 * rrInterval                        # comes early
        if kind == "V":
            time -= 0.25 * rrInterval
        rPeakTimes.append(time)
        symbols.append(str(kind))
        time += rrInterval * (1.3 if kind == "V" else 1.0) * (1 + 0.03 * generator.standard_normal())
        i += 1
    return numpy.array(rPeakTimes), symbols


def makeMockMITBIH(directory, seconds = 150.0, seed = 0):
    """44 synthetic records (the DS1 and DS2 names) in MIT-BIH format: 2 channels at 360 Hz, format 212, beat
    annotations. Same files for the same seed."""
    os.makedirs(directory, exist_ok = True)
    sampleCount = int(round(seconds * SAMPLING_RATE))
    times = numpy.arange(sampleCount) / SAMPLING_RATE
    countOfKind = {"N": 0, "A": 0, "V": 0}
    for record in DS1 + DS2:
        generator = numpy.random.default_rng([seed, int(record)])
        rPeakTimes, symbols = beatTimes(record, seconds, generator)
        amplitude = generator.uniform(0.8, 1.2)
        signal = (
            0.1 * numpy.sin(2 * numpy.pi * 0.25 * times + generator.uniform(0, 6.3))
            + 0.05 * numpy.sin(2 * numpy.pi * 0.05 * times)
        )
        signal += 0.015 * generator.standard_normal(sampleCount)
        halfWidth = int(0.6 * SAMPLING_RATE)
        for rPeakTime, kind in zip(rPeakTimes, symbols):
            centre = int(round(rPeakTime * SAMPLING_RATE))
            first, end = max(0, centre - halfWidth), min(sampleCount, centre + halfWidth)
            signal[first:end] += amplitude * beatWave(kind, times[first:end] - rPeakTime)
            countOfKind[kind] += 1
        signals = numpy.stack([signal, 0.5 * signal + 0.02 * generator.standard_normal(sampleCount)], 1)
        wfdb.wrsamp(
            record,
            fs = SAMPLING_RATE,
            units = ["mV", "mV"],
            sig_name = ["MLII", "V1"],
            p_signal = signals,
            fmt = ["212", "212"],
            adc_gain = [200.0, 200.0],
            baseline = [1024, 1024],
            write_dir = directory
        )
        wfdb.wrann(
            record,
            "atr",
            numpy.round(rPeakTimes * SAMPLING_RATE).astype(int),
            symbol = symbols,
            write_dir = directory
        )
    return countOfKind


# ---------------------------------------------------------------- running a notebook
def isRebuild(notebookPath):
    """The rebuild names its settings in full words (INPUT_DIRECTORY); the old notebook does not (INPUT_DIR)."""
    return "INPUT_DIRECTORY" in open(notebookPath).read()


def prepareNotebook(source, destination, overrides):
    """A copy of the notebook whose constants cell sets the given values just before its anchor line, so everything
    the cell derives after it (the SMOKE folder, the code path, ...) follows."""
    notebook = nbformat.read(source, as_version = 4)
    found = [
        (cell, anchor) for anchor in CONSTANTS_ANCHORS for cell in notebook.cells
        if cell.cell_type == "code" and anchor in cell.source
    ]
    if not found:
        sys.exit(f"{source}: no constants cell (no line containing one of {CONSTANTS_ANCHORS})")
    cell, anchor = found[0]
    lines = cell.source.split("\n")
    anchorLine = next(i for i, line in enumerate(lines) if anchor in line)
    block = ["# ---- set by compare_notebooks.py ----"] + [f"{name} = {value}" for name, value in overrides.items()]
    cell.source = "\n".join(lines[:anchorLine] + block + lines[anchorLine:])
    nbformat.write(notebook, destination)


def runNotebook(path, workingDirectory, kernel):
    notebook = nbformat.read(path, as_version = 4)
    startTime = time.time()
    client = NotebookClient(
        notebook,
        timeout = None,
        kernel_name = kernel,
        resources = {"metadata": {"path": workingDirectory}}
    )
    finished = True
    try:
        client.execute()
    except CellExecutionError as exception:
        finished = False
        print(f"  FAILED: {str(exception).splitlines()[-1] if str(exception) else exception}")
    finally:
        nbformat.write(notebook, path.replace(".ipynb", "_executed.ipynb"))
    return finished, time.time() - startTime


# ---------------------------------------------------------------- comparing files
def withoutVolatile(value):
    if isinstance(value, dict):
        return {key: withoutVolatile(item) for key, item in value.items() if key not in VOLATILE_KEY_SET}
    if isinstance(value, list):
        return [withoutVolatile(item) for item in value]
    return value


def sameArrays(firstPath, secondPath):
    first, second = numpy.load(firstPath, allow_pickle = False), numpy.load(secondPath, allow_pickle = False)
    if isinstance(first, numpy.ndarray):
        first, second = {"": first}, {"": second}
    if set(first.keys()) != set(second.keys()):
        return False, f"different arrays {sorted(set(first.keys()) ^ set(second.keys()))}"
    for key in first.keys():
        firstArray, secondArray = first[key], second[key]
        if firstArray.shape != secondArray.shape or firstArray.dtype != secondArray.dtype:
            return False, (
                f"{key}: shape/dtype {firstArray.shape} {firstArray.dtype} vs {secondArray.shape} "
                f"{secondArray.dtype}"
            )
        if not numpy.array_equal(
            firstArray,
            secondArray,
            equal_nan = numpy.issubdtype(firstArray.dtype, numpy.floating)
        ):
            return False, f"{key}: {int(numpy.sum(firstArray != secondArray))} of {firstArray.size} values differ"
    return True, ""


def sameCSV(firstPath, secondPath, drop = lambda column: False):
    """The first table's columns must be in the second with the same values; the second's extra columns are
    returned (reported)."""
    first, second = pandas.read_csv(firstPath, low_memory = False), pandas.read_csv(secondPath, low_memory = False)
    first = first[[column for column in first.columns if column not in VOLATILE_KEY_SET and not drop(column)]]
    second = second[[column for column in second.columns if column not in VOLATILE_KEY_SET and not drop(column)]]
    extraColumns = sorted(set(second.columns) - set(first.columns))
    if set(first.columns) - set(second.columns):
        return False, f"columns of A missing in B: {sorted(set(first.columns) - set(second.columns))[:8]}", extraColumns
    if len(first) != len(second):
        return False, f"{len(first)} vs {len(second)} rows", extraColumns
    second = second[first.columns]
    for column in first.columns:
        firstValues, secondValues = first[column], second[column]
        if (pandas.api.types.is_numeric_dtype(firstValues) and pandas.api.types.is_numeric_dtype(secondValues)):
            firstNumbers, secondNumbers = firstValues.to_numpy(float), secondValues.to_numpy(float)
            equal = (firstNumbers == secondNumbers) | (numpy.isnan(firstNumbers) & numpy.isnan(secondNumbers))
        else:
            equal = (firstValues.astype(str) == secondValues.astype(str)).to_numpy(bool)
        if not equal.all():
            return False, f"column {column}: {int((~equal).sum())} rows differ", extraColumns
    return True, "", extraColumns


def relativePaths(directory, pattern):
    return {os.path.relpath(path, directory) for path in glob.glob(os.path.join(directory, pattern))}


# ---------------------------------------------------------------- 1. the smoke check of one run
MODEL_ROWS = ("A1", "B1", "B2", "P1", "P2", "M1", "M2")
OUTPUTS = [
    ("jobs finished", "done/*.json"),
    ("fits", "fits/*.npz"),
    ("liquid states", "states/*.npy"),
    ("liquid activity", "liquids/*/*/s*_activity.npz"),
    ("liquid statistics", "liquids/*/*/s*_stats.json"),
    ("Maass's calibration", "liquids/maass_calibration__*.json"),
    ("memory test", "liquids/memory_test*.json"),
    ("picks", "picks/*.json"),
    ("checks", "checks/check_ALL.json")
]
REBUILD_OUTPUTS = [("forgetting time", "liquids/forgetting_time__*.json")]   # the rebuild also measures this (4.8.1)
REBUILD_ROWS = ("Q1", "Q2")                                                 # ... and runs Maass's liquid per beat
RATE_CONFIGURATION_SET = {1, 2, 7, 8, 13, 14, 19, 20}
EXPORT_TABLES = [
    "results.csv",
    "liquids.csv",
    "beats_DS1.csv",
    "beats_DS2.csv",
    "early_class_counts.csv",
    "early_activity.csv",
    "early_scores.csv"
]
REPORTED_CHECK_SET = {"bits_32_vs_64"}       # a measurement the thesis reports, not pass / fail


def smokeCheck(directory):
    problems, countOfOutput = [], {}
    statusPath = os.path.join(directory, "export", "status.json")
    if not os.path.exists(statusPath):
        problems.append("no export/status.json (the run did not reach its export)")
    else:
        status = json.load(open(statusPath))
        doneCount, jobCount = sum(row["done"] for row in status), sum(row["jobs"] for row in status)
        if doneCount != jobCount:
            problems.append(f"{doneCount} of {jobCount} jobs done")
    manifestPath = os.path.join(directory, "manifest.json")
    manifest = json.load(open(manifestPath)) if os.path.exists(manifestPath) else {}
    rebuild = manifest.get("kind") == "lsm_ecg_rebuild"
    for what, pattern in OUTPUTS + (REBUILD_OUTPUTS if rebuild else []):
        countOfOutput[what] = len(relativePaths(directory, pattern))
        if not countOfOutput[what]:
            problems.append(f"no {what}")
    for table in EXPORT_TABLES:
        if not os.path.exists(os.path.join(directory, "export", table)):
            problems.append(f"no export/{table}")
    fittedRowSet = {os.path.basename(path).split("__")[0] for path in relativePaths(directory, "fits/*.npz")}
    expectedRowSet = set(MODEL_ROWS) | (set(REBUILD_ROWS) if rebuild else set())
    if expectedRowSet - fittedRowSet:
        problems.append(f"rows never fitted: {sorted(expectedRowSet - fittedRowSet)}")
    checksPath = os.path.join(directory, "checks", "check_ALL.json")
    if os.path.exists(checksPath):
        for name, result in json.load(open(checksPath)).items():
            if result.get("ok") is False and name not in REPORTED_CHECK_SET:
                problems.append(f"check {name} failed")
    return {"dir": directory, "passed": not problems, "problems": problems, "counts": countOfOutput}


# ---------------------------------------------------------------- 2. the cross-check of two runs
PICKED_ROW_OF_ROW = {"A1": "A1", "B1": "B1", "P1": "P1", "M1": "M1", "B2": "B1", "P2": "P1", "M2": "M1"}


def frontEndTagOf(configuration):
    """The front end of a configuration, numbered as in [1]: filter, normalisation, encoding, readout."""
    index = (int(configuration) - 1) // 2
    filterName = ("morph", "median")[index // 6]
    return f"{filterName}-{('standard', 'robust')[index // 3 % 2]}-{('rate', 'latency', 'multi')[index % 3]}"


def pickedConfigurations(directory, row):
    path = os.path.join(directory, "picks", f"{row}.json")
    return set(json.load(open(path)).get("configs", [])) if os.path.exists(path) else set()


def notMadeByDesign(relativePath, second):
    """Whether an output of the old notebook is one the rebuild (second) does not make, by design: Maass's calibration
    and the memory test under new names (one per front end; the memory test at M1's picks), and the final split (DS1
    -> DS2: its unit, fits, states and refits) at a configuration or front end that is not a pick."""
    top, name = relativePath.split(os.sep)[0], os.path.basename(relativePath)
    parts = name.rsplit(".", 1)[0].split("__")
    configuration = None
    if top == "done":
        if parts[0] in ("cal", "memtest"):
            return True
        if parts[0] == "refit":
            row, frontEndTag = parts[1], parts[2]
        elif len(parts) == 3 and parts[2] == "final":
            row, frontEndTag = parts[0], parts[1]
        else:
            return False
    elif top == "fits":
        if not parts[3].startswith("DS1"):
            return False
        row, configuration = parts[0], int(parts[1][1:])
        frontEndTag = frontEndTagOf(configuration)
    elif top == "states":
        row, frontEndTag = parts[0], parts[1]
    else:
        return False
    if row not in PICKED_ROW_OF_ROW:
        return False
    picked = pickedConfigurations(second, PICKED_ROW_OF_ROW[row])
    if configuration is not None:
        return configuration not in picked
    return frontEndTag not in {frontEndTagOf(pick) for pick in picked}


def filesOfFrontEnd(directory, name):
    """{front end: path} of liquids/<name>__<front end>.json; the old notebook's files have the filter
    (maass_calibration__morph.json) or nothing (memory_test.json: configuration 11's front end)."""
    pathOfFrontEnd = {}
    for path in glob.glob(os.path.join(directory, "liquids", f"{name}*.json")):
        tag = os.path.basename(path)[len(name):-5].lstrip("_") or "morph"
        pathOfFrontEnd[tag if "-" in tag else f"{tag}-robust-multi"] = path
    return pathOfFrontEnd


FLAG_THRESHOLDS = {"macro_f1": 0.05, "f1_SVEB": 0.10, "rate_rel": 0.10, "input_scale_rel": 0.05, "memory_acc": 0.10}


def crossCheck(first, second, exactRowSet):
    required, flagged = [], []                       # required (fail the test) / reported (flagged for a look)
    for what, pattern in (("jobs", "done/*.json"), ("fits", "fits/*.npz"), ("liquid states", "states/*.npy")):
        firstFiles, secondFiles = relativePaths(first, pattern), relativePaths(second, pattern)
        byDesign = {path for path in firstFiles - secondFiles if notMadeByDesign(path, second)}
        missing = firstFiles - secondFiles - byDesign
        if missing:
            required.append(f"{len(missing)} {what} of A missing in B (e.g. {sorted(missing)[:3]})")
        if byDesign:
            flagged.append(
                f"{len(byDesign)} {what} of A not made by B by design: renamed, or the final split away from the "
                f"picks (e.g. {sorted(byDesign)[:3]})"
            )
        if secondFiles - firstFiles:
            flagged.append(f"{len(secondFiles - firstFiles)} {what} only in B (e.g. {sorted(secondFiles - firstFiles)[:3]})")
    for table, drop in (
        ("beats_DS1.csv", lambda column: column.startswith("activity_")),
        ("beats_DS2.csv", lambda column: column.startswith("activity_")),
        ("early_class_counts.csv", lambda column: False)
    ):
        firstPath, secondPath = os.path.join(first, "export", table), os.path.join(second, "export", table)
        if os.path.exists(firstPath) and os.path.exists(secondPath):
            same, reason, extraColumns = sameCSV(firstPath, secondPath, drop)
            if not same:
                required.append(f"export/{table}: {reason}")
            if extraColumns:
                flagged.append(f"export/{table}: columns only in B: {extraColumns}")
    for path in sorted(relativePaths(first, "fits/*.npz") & relativePaths(second, "fits/*.npz")):
        row, configuration, _, training = os.path.basename(path)[:-4].split("__")
        if row in exactRowSet and training.startswith("cv-") and int(configuration[1:]) not in RATE_CONFIGURATION_SET:
            same, reason = sameArrays(os.path.join(first, path), os.path.join(second, path))
            if not same:
                required.append(f"{path}: {reason}")
    # reported: the liquid models
    differencesOfRow = {}
    for path in sorted(relativePaths(first, "fits/*.json") & relativePaths(second, "fits/*.json")):
        firstMetrics = json.load(open(os.path.join(first, path)))["metrics"]
        secondMetrics = json.load(open(os.path.join(second, path)))["metrics"]
        differences = differencesOfRow.setdefault(
            os.path.basename(path).split("__")[0],
            {"fits": 0, "macro_f1": [], "f1_SVEB": []}
        )
        differences["fits"] += 1
        for key in ("macro_f1", "f1_SVEB"):
            differences[key].append(abs(secondMetrics[key] - firstMetrics[key]))
    rows = []
    for row, differences in sorted(differencesOfRow.items()):
        rows.append(
            {
                "row": row,
                "fits": differences["fits"],
                **{f"{key}_mean_abs_diff": float(numpy.mean(differences[key])) for key in ("macro_f1", "f1_SVEB")},
                **{f"{key}_max_abs_diff": float(numpy.max(differences[key])) for key in ("macro_f1", "f1_SVEB")}
            }
        )
        for key in ("macro_f1", "f1_SVEB"):
            if max(differences[key]) > FLAG_THRESHOLDS[key]:
                flagged.append(
                    f"{row}: {key} differs by up to {max(differences[key]):.3f} between the versions "
                    f"(mean {numpy.mean(differences[key]):.3f})"
                )
    for path in sorted(relativePaths(first, "liquids/*/*/s*_stats.json") & relativePaths(second, "liquids/*/*/s*_stats.json")):
        firstRate = json.load(open(os.path.join(first, path)))["rate_hz"]
        secondRate = json.load(open(os.path.join(second, path)))["rate_hz"]
        if abs(secondRate - firstRate) > FLAG_THRESHOLDS["rate_rel"] * max(abs(firstRate), 1e-9):
            flagged.append(f"{path}: firing rate {firstRate:.2f} Hz vs {secondRate:.2f} Hz")
    firstCalibrations, secondCalibrations = (
        filesOfFrontEnd(directory, "maass_calibration__") for directory in (first, second)
    )
    for path in sorted(set(firstCalibrations) & set(secondCalibrations)):
        firstCalibration = json.load(open(firstCalibrations[path]))
        secondCalibration = json.load(open(secondCalibrations[path]))
        if (
            abs(secondCalibration["input_scale"] - firstCalibration["input_scale"])
                > FLAG_THRESHOLDS["input_scale_rel"] * abs(firstCalibration["input_scale"])
        ):
            flagged.append(
                f"{path}: input size {firstCalibration['input_scale']:.4g} vs "
                f"{secondCalibration['input_scale']:.4g}"
            )
        if withoutVolatile(firstCalibration.get("g")) != withoutVolatile(secondCalibration.get("g")):
            flagged.append(f"{path}: gain {firstCalibration.get('g')} vs {secondCalibration.get('g')}")
    firstMemoryTests, secondMemoryTests = (filesOfFrontEnd(directory, "memory_test") for directory in (first, second))
    for frontEndTag in sorted(set(firstMemoryTests) & set(secondMemoryTests)):
        firstSeeds = json.load(open(firstMemoryTests[frontEndTag])).get("seeds", {})
        secondSeeds = json.load(open(secondMemoryTests[frontEndTag])).get("seeds", {})
        for seed in sorted(set(firstSeeds) & set(secondSeeds)):
            for name in sorted(
                key for key in set(firstSeeds[seed]) & set(secondSeeds[seed])
                if isinstance(firstSeeds[seed][key], dict)
                and "accuracy_per_segment_oldest_first" in firstSeeds[seed][key]
            ):
                firstAccuracies = numpy.asarray(firstSeeds[seed][name]["accuracy_per_segment_oldest_first"], float)
                secondAccuracies = numpy.asarray(secondSeeds[seed][name]["accuracy_per_segment_oldest_first"], float)
                if (
                    firstAccuracies.shape == secondAccuracies.shape
                        and numpy.max(numpy.abs(firstAccuracies - secondAccuracies)) > FLAG_THRESHOLDS["memory_acc"]
                ):
                    flagged.append(
                        f"memory test, seed {seed}, {name}: accuracies "
                        f"{numpy.round(firstAccuracies, 2).tolist()} vs "
                        f"{numpy.round(secondAccuracies, 2).tolist()}"
                    )
    for path in sorted(relativePaths(first, "picks/*.json") & relativePaths(second, "picks/*.json")):
        firstPicks = json.load(open(os.path.join(first, path))).get("configs")
        secondPicks = json.load(open(os.path.join(second, path))).get("configs")
        if firstPicks != secondPicks:
            flagged.append(f"{path}: picks {firstPicks} vs {secondPicks}")
    return {"passed": not required, "required": required, "flagged": flagged, "per_row": rows}


def jobSeconds(directory):
    """Seconds per model row of every job a run timed (from its benchmark/timings_*.json files)."""
    secondsOfRow = {}
    for path in glob.glob(os.path.join(directory, "benchmark", "timings_*.json")):
        for job in (json.load(open(path)).get("times", {}) or {}).get("jobs", []):
            row = job["job"].split("/")[1] if job["job"].startswith("refit/") else job["job"].split("/")[0]
            secondsOfRow[row] = secondsOfRow.get(row, 0.0) + float(job["seconds"])
    return secondsOfRow


def writeReport(outputDirectory, smokes, cross = None, times = None):
    passed = all(smoke["passed"] for smoke in smokes) and (cross is None or cross["passed"])
    lines = [f"# Notebook test: {'PASSED' if passed else 'FAILED'}", ""]
    for tag, smoke in zip("AB", smokes):
        lines += [
            f"## Run {tag}: {'complete' if smoke['passed'] else 'NOT complete'}",
            "",
            f"`{smoke['dir']}`",
            "",
            "| output | files |",
            "|---|---|"
        ] + [f"| {what} | {count} |" for what, count in smoke["counts"].items()]
        lines += [""] + [f"- PROBLEM: {problem}" for problem in smoke["problems"]] + [""]
    if cross is not None:
        lines += [
            "## Cross-check",
            "",
            "Required (must be identical): " + ("all identical" if cross["passed"] else "DIFFERENCES"),
            ""
        ]
        lines += [f"- {difference}" for difference in cross["required"][:30]]
        lines += [
            "",
            "How far the models are apart (absolute differences of the fits' metrics, A vs B):",
            "",
            "| row | fits | macro F1 mean / max | SVEB F1 mean / max |",
            "|---|---|---|---|"
        ]
        lines += [
            f"| {row['row']} | {row['fits']} | {row['macro_f1_mean_abs_diff']:.4f} / "
            f"{row['macro_f1_max_abs_diff']:.4f} | {row['f1_SVEB_mean_abs_diff']:.4f} / "
            f"{row['f1_SVEB_max_abs_diff']:.4f} |" for row in cross["per_row"]
        ]
        lines += ["", "Flagged for a look (reported, not failed):", ""] + (
            [f"- {difference}" for difference in cross["flagged"][:40]] or ["- nothing"]
        )
    if times and all(times):
        firstSeconds, secondSeconds = times
        lines += ["", "## Seconds per row (all jobs of the row)", "", "| row | A | B | B / A |", "|---|---|---|---|"]
        for row in sorted(set(firstSeconds) | set(secondSeconds)):
            first, second = firstSeconds.get(row), secondSeconds.get(row)
            lines.append(
                f"| {row} | {first:.0f} | {second:.0f} | {second / first:.2f} |" if first and second
                else f"| {row} | {first} | {second} | |"
            )
    os.makedirs(outputDirectory, exist_ok = True)
    open(os.path.join(outputDirectory, "report.md"), "w").write("\n".join(lines) + "\n")
    json.dump(
        {"passed": passed, "runs": smokes, "cross_check": cross, "seconds_per_row": times},
        open(os.path.join(outputDirectory, "report.json"), "w"),
        indent = 1
    )
    print("\n".join(lines))
    return passed


# ---------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser(description = __doc__.split("\n\n")[0])
    parser.add_argument("first")
    parser.add_argument("second", nargs = "?")
    parser.add_argument("--dir", dest = "directory", default = "compare_run")
    parser.add_argument("--gpus", default = '"ALL"')
    parser.add_argument("--record-seconds", dest = "recordSeconds", type = float, default = 150.0)
    parser.add_argument("--smoke-seconds", dest = "smokeSeconds", type = int, default = 60)
    parser.add_argument("--exact-rows", dest = "exactRows", default = "A1")
    parser.add_argument("--kernel", default = "python3")
    parser.add_argument("--skip-run", dest = "skipRun", action = "store_true")
    parser.add_argument("--compare-only", dest = "compareOnly", action = "store_true")
    arguments = parser.parse_args()
    exactRowSet = {row.strip() for row in arguments.exactRows.split(",") if row.strip()}
    notebooks = [notebook for notebook in (arguments.first, arguments.second) if notebook]
    if arguments.compareOnly:
        outputDirectories, reportDirectory = notebooks, os.path.dirname(os.path.abspath(notebooks[0].rstrip("/")))
    else:
        root = reportDirectory = os.path.abspath(arguments.directory)
        dataDirectory = os.path.join(root, "mock_mitbih")
        if not os.path.exists(os.path.join(dataDirectory, "234.atr")):
            print(f"mock data: {makeMockMITBIH(dataDirectory, arguments.recordSeconds)} beats in {dataDirectory}")
        outputDirectories = []
        for tag, notebook in zip("AB", notebooks):
            workDirectory = os.path.join(root, f"out_{tag}")
            outputDirectories.append(workDirectory + "_smoke")      # SMOKE writes to the work folder + "_smoke"
            if arguments.skipRun:
                continue
            shutil.rmtree(workDirectory + "_smoke", ignore_errors = True)
            destination = os.path.join(root, f"notebook_{tag}.ipynb")
            if isRebuild(notebook):
                overrides = {
                    "INPUT_DIRECTORY": repr(dataDirectory),
                    "WORK_DIRECTORY": repr(workDirectory),
                    "SCRATCH_DIRECTORY": repr(workDirectory + "/scratch"),
                    "MODE": '"SMOKE"',
                    "SELF_TEST": "False",
                    "SHARE": '"ALL"',
                    "GPU": arguments.gpus.replace('"all"', '"ALL"'),
                    "MERGE_DIRECTORIES": "[]",
                    "MERGE_STATES": "False",
                    "DOWNLOAD_DIRECTORY": "None",
                    "SMOKE_SECONDS": str(arguments.smokeSeconds),
                    "STACK_SEEDS": "True",
                    "CHUNK_RECORDS": "True",
                    "CODE_DIRECTORY": repr(os.path.dirname(os.path.abspath(notebook)))
                }
            else:
                overrides = {
                    "INPUT_DIR": repr(dataDirectory),
                    "WORK_DIR": repr(workDirectory),
                    "SCRATCH_DIR": repr(workDirectory + "/scratch"),
                    "MODE": '"SMOKE"',
                    "SELF_TEST": "False",
                    "SHARE": '"ALL"',
                    "GPUS": arguments.gpus.replace('"ALL"', '"all"'),
                    "MERGE_DIRS": "[]",
                    "MERGE_STATES": "False",
                    "DOWNLOAD_DIR": "None",
                    "REPLICATION_DIR": '""',
                    "T1_ROWS": '""',
                    "SMOKE_SECONDS": str(arguments.smokeSeconds),
                    "STACK": "True",
                    "CHUNKS": "True",
                    "CODE_DIR": repr(os.path.dirname(os.path.abspath(notebook)))
                }
            prepareNotebook(notebook, destination, overrides)
            print(f"== running notebook {tag}: {notebook}")
            finished, seconds = runNotebook(destination, root, arguments.kernel)
            print(
                f"   {'finished' if finished else 'STOPPED WITH AN ERROR'} in {seconds / 60:.1f} min "
                f"(executed copy: {destination.replace('.ipynb', '_executed.ipynb')}, log: "
                f"{workDirectory}_smoke/logs/latest.log)"
            )
    smokes = [smokeCheck(directory) for directory in outputDirectories]
    cross = crossCheck(outputDirectories[0], outputDirectories[1], exactRowSet) if len(outputDirectories) == 2 else None
    times = tuple(jobSeconds(directory) for directory in outputDirectories) if len(outputDirectories) == 2 else None
    sys.exit(0 if writeReport(reportDirectory, smokes, cross, times) else 1)


if __name__ == "__main__":
    main()
