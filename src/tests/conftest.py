"""Shared fixtures: the authors' code, and small mock MIT-BIH data written once per test session."""
import os
import sys

import numpy
import pytest
import wfdb

TESTS_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TESTS_DIRECTORY))

from lsm_ecg.config import config                            # noqa: E402  (found through the path above)
from lsm_ecg.config.settings import Settings                 # noqa: E402
from lsm_ecg.data.heartbeat_data import HeartbeatData        # noqa: E402
from lsm_ecg.environment.authors_code import AuthorsCode     # noqa: E402

AUTHORS_REPOSITORY = os.environ.get("LSM_AUTHORS_REPOSITORY", os.path.expanduser("~/.cache/lsm_ecg_authors_repo"))   # cloned if missing
# every symbol of Table 3.1 and some that are not beats of the three classes (F, Q, /, f) or not beats at all (+, ~)
EXTRA_SYMBOLS = ["L", "R", "e", "j", "a", "J", "S", "E", "F", "Q", "/", "f"]


def mockRecords(directory, seconds = 90.0, seed = 0):
    """The 44 record names, `seconds` long, MLII first except in 114 (V5 first, as in the real record). Beats every
    0.8 s, mostly N, an A and a V early in every record, every other symbol somewhere; non-beat annotations too.
    Returns {record: (MLII signal, beat samples, symbols)} as written."""
    os.makedirs(directory, exist_ok = True)
    sampleCount = int(seconds * config.SAMPLING_RATE)
    times = numpy.arange(sampleCount) / config.SAMPLING_RATE
    truthOfRecord = {}
    for iRecord, record in enumerate(config.DS1 + config.DS2):
        generator = numpy.random.default_rng([seed, int(record)])
        rPeaks = (
            numpy.arange(int(0.5 * config.SAMPLING_RATE), sampleCount - 10, int(0.8 * config.SAMPLING_RATE))
            + generator.integers(-20, 20)
        )
        rPeaks = rPeaks[(rPeaks > 0) & (rPeaks < sampleCount)]
        if record == "100":                 # beats right at the edges: R - 288 < 0 dropped, R = 288 kept, ...
            rPeaks = numpy.unique(
                numpy.concatenate(
                    [
                        [100, 287, 288],
                        rPeaks[(rPeaks > 300) & (rPeaks < sampleCount - 300)],
                        [sampleCount - 289, sampleCount - 288]
                    ]
                )
            )
        symbols = generator.choice(["N", "A", "V"], len(rPeaks), p = [0.8, 0.1, 0.1]).astype(object)
        symbols[3], symbols[5] = "A", "V"
        for iSymbol, symbol in enumerate(EXTRA_SYMBOLS):
            if (iRecord + iSymbol) % 4 == 0 and 8 + iSymbol < len(symbols):
                symbols[8 + iSymbol] = symbol
        mlii = 0.05 * numpy.sin(2 * numpy.pi * 0.3 * times + iRecord) + 0.01 * generator.standard_normal(sampleCount)
        for rPeak, symbol in zip(rPeaks, symbols):
            amplitude = 1.0 if symbol != "V" else -0.8
            mlii += amplitude * numpy.exp(-0.5 * ((times - rPeak / config.SAMPLING_RATE) / 0.012) ** 2)
        otherLead = 0.3 * numpy.cos(2 * numpy.pi * 1.1 * times)                 # a different lead
        signals = [otherLead, mlii] if record == "114" else [mlii, otherLead]
        names = ["V5", "MLII"] if record == "114" else ["MLII", "V1"]
        wfdb.wrsamp(
            record,
            fs = config.SAMPLING_RATE,
            units = ["mV", "mV"],
            sig_name = names,
            p_signal = numpy.stack(signals, 1),
            fmt = ["212", "212"],
            adc_gain = [200.0, 200.0],
            baseline = [1024, 1024],
            write_dir = directory
        )
        nonBeatSamples = numpy.array([rPeaks[2] + 30, rPeaks[4] + 40])          # non-beat annotations: rhythm and noise
        allSamples = numpy.concatenate([rPeaks, nonBeatSamples])
        allSymbols = list(symbols) + ["+", "~"]
        order = numpy.argsort(allSamples, kind = "stable")
        wfdb.wrann(
            record,
            "atr",
            allSamples[order],
            symbol = [allSymbols[i] for i in order],
            write_dir = directory,
            aux_note = ["(N" if allSymbols[i] == "+" else "" for i in order]
        )
        truthOfRecord[record] = (
            wfdb.rdrecord(os.path.join(directory, record)).p_signal[:, 1 if record == "114" else 0],
            rPeaks,
            list(symbols)
        )
    return truthOfRecord


@pytest.fixture(scope = "session")
def authorsCode():
    return AuthorsCode(AUTHORS_REPOSITORY)


@pytest.fixture(scope = "session")
def mockDirectory(tmp_path_factory):
    directory = tmp_path_factory.mktemp("mitbih")
    truthOfRecord = mockRecords(str(directory))
    return str(directory), truthOfRecord


@pytest.fixture(scope = "session")
def settings(mockDirectory, tmp_path_factory):
    workDirectory = tmp_path_factory.mktemp("work")
    return Settings(inputDirectory = mockDirectory[0], workDirectory = str(workDirectory), mode = "FULL").derive()


@pytest.fixture(scope = "session")
def heartbeatData(settings, authorsCode):
    return HeartbeatData(settings, authorsCode, log = lambda message: None)
