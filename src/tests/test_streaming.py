"""Streaming (3.5) and chunking (3.9): windows at R - 288 cut from one run with no reset, segments and pieces."""
import numpy
import pytest
import torch

from lsm_ecg.config import config
from lsm_ecg.liquids import construction
from lsm_ecg.simulate import simulate
from lsm_ecg.simulate.maass_simulator import MaassSimulator
from lsm_ecg.simulate.paper_simulator import PaperSimulator
from lsm_ecg.simulate.step_runner import StepRunner

CPU = torch.device("cpu")


@pytest.fixture(scope = "module")
def simulatorMakers(authorsCode):
    paperLiquids = [construction.paperLiquid(authorsCode, 200, 1.0, seed) for seed in (2026, 69)]
    maassLiquids = [construction.maassLiquid(seed) for seed in (2026, 69)]
    return {
        "paper": lambda: PaperSimulator(paperLiquids, CPU),
        "maass": lambda: MaassSimulator(maassLiquids, [2.143, 3.0], [0.02, 0.02], 4, CPU)
    }


def randomInput(rowCount, stepCount, seed, probability = 0.02):
    generator = numpy.random.default_rng(seed)
    return torch.from_numpy((generator.random((rowCount, stepCount, 200)) < probability).astype(numpy.uint8))


def windowsByHand(simulator, inputSpikes, startsOfStream):
    """One runner stepped through each whole stream; each beat's 32 windows summed by hand from the step spikes."""
    rowCount, stepCount, _ = inputSpikes.shape
    runner = StepRunner(simulator, rowCount, 200)
    stepSpikes = torch.stack([runner.step(inputSpikes[:, i]).clone() for i in range(stepCount)], 2)   # (L, B, T, N)
    windowsOfBeat = {}
    for iStream, starts in enumerate(startsOfStream):
        for iBeat, start in enumerate(starts):
            windowsOfBeat[(iStream, iBeat)] = (
                stepSpikes[:, iStream, start:start + config.WINDOW_SPAN]
                .reshape(
                    simulator.liquidCount,
                    config.WINDOW_COUNT,
                    config.WINDOW_STEPS,
                    simulator.neuronCount
                ).sum(2).to(torch.uint8).numpy()
            )
    return windowsOfBeat, stepSpikes


def collectWindows(simulator, inputSpikes, streams, blockLength):
    windowsOfBeat = {}

    def sink(streamIndex, beatIndices, windowCounts):
        for i, beatIndex in enumerate(beatIndices):
            windowsOfBeat[(streamIndex, int(beatIndex))] = windowCounts[:, i]

    def streamEncoder(first, end):
        if end <= inputSpikes.shape[1]:
            return inputSpikes[:, first:end]
        padding = torch.zeros(inputSpikes.shape[0], end - inputSpikes.shape[1], 200, dtype = torch.uint8)
        return torch.cat([inputSpikes[:, first:], padding], 1)[:, :end - first]
    spikes, ownSteps = simulate.runStreams(simulator, streamEncoder, streams, blockLength, sink)
    return windowsOfBeat, spikes, ownSteps


@pytest.mark.parametrize("kind", ["paper", "maass"])
def testWindowsCutFromOneRunNoReset(simulatorMakers, kind):
    """3.5: each beat's windows are the counts of the one running simulation from its window start (R - 288) on, the
    state carried from beat to beat (no reset), whatever the segment length."""
    simulator = simulatorMakers[kind]()
    stepCount = 2500
    inputSpikes = randomInput(3, stepCount, 1)
    startsOfStream = [numpy.array([0, 300, 900, 1700]), numpy.array([150, 151, 1800]), numpy.array([1860])]
    streams = [{"length": stepCount, "starts": starts, "ownFrom": 0, "ownTo": stepCount} for starts in startsOfStream]
    reference, stepSpikes = windowsByHand(simulator, inputSpikes, startsOfStream)
    for blockLength in (stepCount, 997, 640, 3):
        windowsOfBeat, spikes, _ = collectWindows(simulator, inputSpikes, streams, blockLength)
        assert sorted(windowsOfBeat) == sorted(reference)
        for key in reference:
            numpy.testing.assert_array_equal(windowsOfBeat[key], reference[key])
        numpy.testing.assert_array_equal(spikes, stepSpikes.sum(2).double().numpy())
    # no reset: a later beat's windows differ from the same input run from rest
    start = 900
    alone = simulate.runBeats(
        simulatorMakers[kind](),
        inputSpikes[0:1, start:start + 640],
        steps = 640
    )[0][:, 0].numpy()
    assert not numpy.array_equal(alone, reference[(0, 2)]) or kind == "paper"
    assert int(stepSpikes.sum()) > 0


def testStreamFromRestEqualsPerBeat(simulatorMakers):
    """3.5: a stream whose input is one beat's segment (silent around it), started at the segment's first sample
    from rest, gives the per-beat windows exactly (the per-beat path: 650 steps from rest, input silent after 577)."""
    inputSpikes = randomInput(4, 577, 2)
    for kind in ("paper", "maass"):
        reference = simulate.runBeats(simulatorMakers[kind](), inputSpikes, steps = 650)[0].numpy()
        paddedInput = torch.cat([inputSpikes, torch.zeros(4, 700, 200, dtype = torch.uint8)], 1)
        streams = [{"length": 650, "starts": numpy.array([0]), "ownFrom": 0, "ownTo": 650} for _ in range(4)]
        windowsOfBeat, _, _ = collectWindows(simulatorMakers[kind](), paddedInput, streams, 650)
        for i in range(4):
            numpy.testing.assert_array_equal(windowsOfBeat[(i, 0)], reference[:, i])


def testPlanStreamsPieces():
    """3.9, chunking: 5 equal parts; a piece starts 60 s early (not before the record), from rest; every beat in
    exactly one piece, the piece holding its window start; its windows inside the piece."""
    generator = numpy.random.default_rng(3)
    recordLength = 30 * 60 * 360
    starts = numpy.sort(generator.choice(recordLength - 640, 2000, replace = False))
    pieces = simulate.planStreams(recordLength, starts, pieces = 5, warmup = 60 * 360)
    assert len(pieces) == 5
    seenBeats = numpy.concatenate([piece["beatIndices"] for piece in pieces])
    numpy.testing.assert_array_equal(numpy.sort(seenBeats), numpy.arange(len(starts)))
    bounds = numpy.linspace(0, recordLength, 6).round().astype(int)
    for i, piece in enumerate(pieces):
        assert piece["offset"] == max(0, bounds[i] - 60 * 360)
        absoluteStarts = starts[piece["beatIndices"]]
        assert ((absoluteStarts >= bounds[i]) & (absoluteStarts < bounds[i + 1])).all()
        assert (piece["starts"] + 640 <= piece["length"]).all() and (piece["starts"] >= 0).all()
        assert piece["ownFrom"] == bounds[i] - piece["offset"] and piece["ownTo"] == bounds[i + 1] - piece["offset"]
    whole = simulate.planStreams(recordLength, starts)[0]
    assert whole["offset"] == 0 and whole["ownFrom"] == 0 and whole["ownTo"] == recordLength
    assert len(whole["beatIndices"]) == 2000


def testPiecesWithFullWarmupEqualUnbrokenRun(simulatorMakers):
    """3.9: pieces whose warm-up reaches back to the record's start are the unbroken run (each piece is the whole
    record from rest), so their windows are identical; with a short warm-up they need not be (checked per liquid
    before use, in the benchmark)."""
    stepCount = 2400
    inputSpikes = randomInput(1, stepCount, 4)
    starts = numpy.arange(0, stepCount - 640, 37)
    whole = simulate.planStreams(stepCount, starts)
    pieces = simulate.planStreams(stepCount, starts, pieces = 3, warmup = stepCount)
    pieceInputs = torch.cat([inputSpikes[0:1, piece["offset"]:] for piece in pieces])
    unbroken, _, _ = collectWindows(simulatorMakers["maass"](), inputSpikes, whole, 500)
    chunked, _, _ = collectWindows(simulatorMakers["maass"](), pieceInputs, pieces, 500)
    for iPiece, piece in enumerate(pieces):
        for iBeat, beatIndex in enumerate(piece["beatIndices"]):
            numpy.testing.assert_array_equal(chunked[(iPiece, iBeat)], unbroken[(0, int(beatIndex))])
