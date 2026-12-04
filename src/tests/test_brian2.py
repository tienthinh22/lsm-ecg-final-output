"""Table 3.10: our simulator against Brian2, both liquids; and the 32 / 64-bit measurement (3.9)."""
import numpy
import torch

from lsm_ecg import brian2_check
from lsm_ecg.liquids import construction

CPU = torch.device("cpu")


def testBrian2PaperLiquid(authorsCode):
    """Table 3.10: the liquid of [1] with the update of Eqs. 17-19: open loop within 1e-9, identical spikes closed
    loop."""
    liquid = construction.paperLiquid(authorsCode, 200, 0.4, 2026)
    generator = numpy.random.default_rng(0)
    inputs = [(generator.random((90, 200)) < probability).astype(numpy.uint8) for probability in (0.01, 0.03)]
    comparison = brian2_check.compare(liquid, inputs, steps = 110)
    assert comparison["pass"] and comparison["closed_loop_identical"] and comparison["spikes"] > 100, comparison


def testBrian2MaassLiquid():
    """Table 3.10: Maass's liquid at 28 sub-steps, g = 2.143, from random starting voltages: open loop within 1e-9 on
    voltages, currents and synapse states, no threshold decision different; closed loop compared."""
    liquid = construction.maassLiquid(2026)
    generator = numpy.random.default_rng(1)
    inputs = [(generator.random((30, 200)) < 0.05).astype(numpy.uint8)]
    voltagesOfInput = [generator.uniform(0.9, 1.0, liquid.neuronCount)]
    comparison = brian2_check.compare(
        liquid,
        inputs,
        steps = 36,
        gain = 2.143,
        inputSize = 0.03,
        subSteps = 28,
        voltagesOfInput = voltagesOfInput
    )
    assert comparison["pass"] and comparison["spikes"] > 20, comparison
    assert comparison["closed_loop_identical"], comparison


def testBits32Versus64Reported(authorsCode):
    """3.9: the 32-bit run against the 64-bit path with the same spikes forced: a measurement, reported. Here only
    that it is computed and small for the voltages (the thesis reports up to 2e-5 for Maass's, 1e-6 for [1]'s)."""
    generator = numpy.random.default_rng(2)
    paperLiquid = construction.paperLiquid(authorsCode, 200, 0.4, 69)
    comparison = brian2_check.bitsComparison(
        paperLiquid,
        [(generator.random((60, 200)) < 0.02).astype(numpy.uint8)],
        70,
        CPU
    )
    assert comparison["worst_by_state"]["u"] < 1e-5
    maassLiquid = construction.maassLiquid(69)
    comparison = brian2_check.bitsComparison(
        maassLiquid,
        [(generator.random((20, 200)) < 0.05).astype(numpy.uint8)],
        25,
        CPU,
        gain = 2.143,
        inputSize = 0.03,
        subSteps = 28,
        voltagesOfInput = [numpy.full(maassLiquid.neuronCount, 0.95)]
    )
    assert comparison["worst_by_state"]["u"] < 1e-4 and "R" in comparison["worst_by_state"]
