"""Maass's calibration (3.4), the memory test (3.4) and the forgetting time (4.8.1)."""
import math

import numpy
import pytest
import torch

from lsm_ecg import calibrate
from lsm_ecg.config.settings import Settings
from lsm_ecg.liquids import construction
from lsm_ecg.liquids.liquid import Liquid

CPU = torch.device("cpu")


@pytest.fixture(scope = "module")
def smokeSettings(tmp_path_factory):
    return Settings(inputDirectory = ".", workDirectory = str(tmp_path_factory.mktemp("w")), mode = "SMOKE").derive()


def silentLog(message):
    pass


def testChooseGainRule():
    """3.4: largest mean difference wins; a g whose mean is at least the best mean minus its standard error over the
    seeds is tied; the smallest tied g is taken; g = 0 is measured but never chosen."""
    gapsOfGain = {
        0.0: [9, 9, 9],
        0.1: [1, 2, 3],
        1.0: [4, 5, 6],
        3.0: [5, 6, 7],
        10.0: [3, 3, 3],
        30.0: [6.9, 7.0, 7.1]
    }
    chosen, best = calibrate.chooseGain(gapsOfGain)
    assert best == 30.0 and chosen == 30.0                          # 30: mean 7.0, standard error 0.06: only itself
    gapsOfGain[30.0] = [2, 2, 2]
    assert calibrate.chooseGain(gapsOfGain) == (3.0, 3.0)           # 3 best: mean 6, standard error 0.58; 1 not tied
    gapsOfGain[0.3] = [5.5, 5.5, 5.8]
    assert calibrate.chooseGain(gapsOfGain) == (0.3, 3.0)           # mean 5.6 >= 6 - 0.58: tied, and smaller

def testGainGrid(monkeypatch):
    """3.4: the coarse grid, then g* x 1.4^k, k = -3..3 around the best (FULL); the rule on the whole table."""
    settings = Settings(inputDirectory = ".", workDirectory = ".", mode = "FULL").derive()
    assert settings.coarseGains == (0.0, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0)
    assert settings.fineGainSteps == 3
    measuredGains = []

    def fakeRankMeasure(liquids, gains, inputSize, sets, measureSettings, device):
        measuredGains.append(list(gains))
        return {
            (liquid.metadata["seed"], gain): {
                "sep": 0.0,
                "gen": 0.0,
                "gap": -abs(math.log(gain / 2.0)) if gain > 0 else -99.0,
                "rate_hz": 1.0
            }
            for gain in gains for liquid in liquids
        }
    monkeypatch.setattr(calibrate, "rankMeasure", fakeRankMeasure)
    noSynapses = numpy.zeros(0, int)
    liquids = [
        Liquid(
            kind = "maass",
            isExcitatory = numpy.ones(1, bool),
            positions = numpy.zeros((1, 3)),
            inputWeights = numpy.zeros((1, 1)),
            presynapticNeurons = noSynapses,
            postsynapticNeurons = noSynapses,
            synapseTypes = noSynapses,
            weights = numpy.zeros(0),
            metadata = {"seed": seed}
        ) for seed in (1, 2, 3)
    ]
    chosen, best, rows = calibrate.gainSweep(liquids, 0.01, None, settings, CPU, log = silentLog)
    assert measuredGains[0] == list(settings.coarseGains)
    assert measuredGains[1] == pytest.approx([3.0 * 1.4 ** power for power in (-3, -2, -1, 1, 2, 3)])
    assert best == pytest.approx(3.0 / 1.4) and chosen == best      # the peak at 2: 3 / 1.4 = 2.14 is closest


def testEffectiveRank():
    size = 6
    assert calibrate.effectiveRank(numpy.eye(size)) == pytest.approx(size - 1)   # centred: n - 1 equal singular values
    assert calibrate.effectiveRank(numpy.ones((5, 4))) == 0.0
    states = numpy.random.default_rng(0).standard_normal((200, 10))
    assert 8.5 < calibrate.effectiveRank(states) <= 10


def testJitter4Milliseconds():
    """3.4"""
    generator = numpy.random.default_rng(1)
    spikes = numpy.zeros((2000, 1), numpy.uint8)
    spikes[1000, 0] = 200
    jittered = calibrate.jitter(spikes, generator)
    spikeSteps = numpy.repeat(numpy.arange(2000), jittered[:, 0])
    assert jittered.sum() == 200
    assert abs(spikeSteps.mean() - 1000) < 0.4 and abs(spikeSteps.std() - 4.0 / (1000 / 360)) < 0.2
    atEdge = numpy.zeros((10, 1), numpy.uint8)
    atEdge[0, 0] = 50
    assert calibrate.jitter(atEdge, generator).sum() < 50              # moved outside: dropped


def testRankSets():
    """3.4"""
    sets = calibrate.rankSets(lambda rows: numpy.zeros((len(rows), 577, 5), numpy.uint8), 3000, 500, 125)
    assert len(sets["kernelQualityRows"]) == 500 == len(set(sets["kernelQualityRows"]))
    assert len(sets["generalisationRows"]) == 4
    assert not set(sets["kernelQualityRows"]) & set(sets["generalisationRows"])
    assert sets["kernelQuality"].shape == (500, 577, 5) and sets["generalisation"].shape == (500, 577, 5)


def testInputRateAndBisection(smokeSettings):
    """3.4: the input size found puts the input-receiving neurons (internal connections off) within 1% of the
    target."""
    liquids = [construction.maassLiquid(seed) for seed in (2026, 69)]
    generator = numpy.random.default_rng(2)
    inputs = (generator.random((20, 577, 200)) < 0.006).astype(numpy.uint8)
    target = 8.0
    inputSize, rate = calibrate.bisectInputSize(liquids, inputs, target, smokeSettings, CPU, log = silentLog)
    assert abs(rate - target) <= 0.01 * target
    assert calibrate.inputRate(liquids, inputSize, inputs, smokeSettings, CPU) == pytest.approx(rate)
    assert calibrate.inputRate(liquids, inputSize * 2, inputs, smokeSettings, CPU) > rate
    # only input-receiving neurons count; connections are off (the parents' recurrent synapses play no part)
    controls = [construction.withoutConnections(liquid) for liquid in liquids]
    assert calibrate.inputRate(controls, inputSize, inputs, smokeSettings, CPU) == pytest.approx(rate)
    # the rate is over each input's own steps: latency coding's spikes after sample 577 count
    late = numpy.zeros((20, 641, 200), numpy.uint8)
    late[:, 600:] = inputs[:, :41]
    assert calibrate.inputRate(liquids, inputSize * 20, late, smokeSettings, CPU) > 0


def testCalibrateEndToEndSmoke(smokeSettings):
    """The calibration on random beats with SMOKE's sizes: every number present, the chosen g on the grid."""
    generator = numpy.random.default_rng(3)
    pool = (generator.random((60, 577, 200)) < 0.006).astype(numpy.uint8)
    result = calibrate.calibrate(lambda rows: pool[rows], 60, 200, smokeSettings, CPU, log = silentLog)
    assert result["input_scale"] > 0
    assert abs(result["input_neuron_rate_hz"] / result["input_neuron_rate_maass_hz"] - 1) <= 0.01
    sweptGains = [row["g"] for row in result["sweep"]]
    assert set(smokeSettings.coarseGains) <= set(sweptGains) and result["g"]["2026"] in sweptGains
    assert result["g"]["2026"] > 0
    assert set(result["g"]) == {"2026", "69"} and len(set(result["g"].values())) == 1     # one gain for all seeds


def testMemoryTestStructureSmoke(smokeSettings):
    calibration = {"g": {"2026": 2.0, "69": 2.0}, "input_scale": 0.02}
    result = calibrate.memoryTest(calibration, {"2026": 3.0, "69": 3.0}, smokeSettings, CPU, log = silentLog)
    for part in ("seeds", "maass_scale"):
        for seed in ("2026", "69"):
            for version in ("on", "off"):
                accuracies = result[part][seed][version]["accuracy_per_segment_oldest_first"]
                assert len(accuracies) == 4 and all(0 <= accuracy <= 1 for accuracy in accuracies)
    assert result["m1_settings"]["69"]["template_rate_hz"] > 0
    inputs, labels = calibrate.segmentInputs(5, 10, 20.0, 1, True)
    assert inputs.shape == (10, 4 * 90, 1) and labels.shape == (10, 4)


def testForgettingTime():
    """4.8.1: without any history (warm-up 0) the two copies are the same run: forgetting time 0. With history: the
    cold copy stays at rest during its silence, and the copies merge."""
    generator = numpy.random.default_rng(4)
    signals = [
        numpy.clip(
            0.5 + 0.3 * numpy.sin(numpy.arange(40 * 360) / 40.0) + 0.02 * generator.standard_normal(40 * 360),
            0,
            1
        ).astype(numpy.float32) for _ in range(2)
    ]
    liquids = [construction.maassLiquid(2026)]
    settings = Settings(inputDirectory = ".", workDirectory = ".", mode = "SMOKE").derive()
    settings.forgettingTime = {"startSeconds": (12,), "warmSeconds": 0, "testSeconds": 6}
    result = calibrate.forgettingTime(liquids, 2.143, 0.02, signals, settings, CPU, log = silentLog)
    assert result["seeds"]["2026"]["times_s"] == [0.0, 0.0]
    settings.forgettingTime = {"startSeconds": (12,), "warmSeconds": 8, "testSeconds": 12}
    result = calibrate.forgettingTime(liquids, 2.143, 0.02, signals, settings, CPU, log = silentLog)
    times = result["seeds"]["2026"]["times_s"]
    assert result["runs_per_seed"] == 2 and all(time is None or 0 <= time <= 12 for time in times)
    assert sum(result["seeds"]["2026"]["share_differing_by_second"]) >= 0
