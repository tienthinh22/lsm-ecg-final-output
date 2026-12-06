"""The two liquids (3.4, Table 3.5), the three corrections, the controls (3.7) and the simulator (3.9)."""
import dataclasses
import itertools
import math

import numpy
import pytest
import snntorch
import torch

from lsm_ecg.config import config
from lsm_ecg.liquids import construction, loops
from lsm_ecg.liquids.liquid import Liquid
from lsm_ecg.simulate import simulate
from lsm_ecg.simulate.maass_simulator import MaassSimulator
from lsm_ecg.simulate.paper_simulator import PaperSimulator
from lsm_ecg.simulate.step_runner import StepRunner

CPU = torch.device("cpu")
FLOAT64 = torch.float64


@pytest.fixture(scope = "module")
def paperLiquids(authorsCode):
    return {seed: construction.paperLiquid(authorsCode, 200, 1.3, seed) for seed in (2026, 69, 420)}


@pytest.fixture(scope = "module")
def maassLiquids():
    return {seed: construction.maassLiquid(seed) for seed in (2026, 69, 420)}


# ---------------------------------------------------------------- the liquid of [1]
def testPaperStructure(paperLiquids):
    """Table 3.5"""
    for liquid in paperLiquids.values():
        assert liquid.neuronCount == 343 and liquid.isExcitatory.sum() == int(343 * 0.8) and liquid.kind == "paper"
        assert sorted(map(tuple, liquid.positions.astype(int).tolist())) == [
            (x, y, z) for x in range(7) for y in range(7) for z in range(7)
        ]
        assert (liquid.weights[liquid.synapseTypes < 2] > 0).all()        # sign by presynaptic type
        assert (liquid.weights[liquid.synapseTypes >= 2] < 0).all()
        assert not (liquid.presynapticNeurons == liquid.postsynapticNeurons).any()
        assert liquid.inputWeights.shape == (200, 343) and (liquid.inputWeights >= 0).all()


def testCorrection1GammaMean(paperLiquids):
    """3.4, correction 1: recurrent weights Gamma(shape 1) with mean mu (0.020, 0.025, 0.050, 0.040) before the code's
    fan-in division. The authors' unpatched call gives mean 1 / mu."""
    for synapseType, mean in enumerate((0.020, 0.025, 0.050, 0.040)):
        draws = []
        for liquid in paperLiquids.values():
            fanIn = numpy.maximum(numpy.bincount(liquid.postsynapticNeurons, minlength = liquid.neuronCount), 1)
            isType = liquid.synapseTypes == synapseType
            draws.append(numpy.abs(liquid.weights[isType]) * fanIn[liquid.postsynapticNeurons[isType]])
        allDraws = numpy.concatenate(draws)
        standardError = allDraws.std() / math.sqrt(len(allDraws))
        assert abs(allDraws.mean() - mean) < 4 * standardError + 1e-12, (synapseType, allDraws.mean(), mean)
    with construction.gammaAsDescribed():                                   # the sampler itself, large sample
        torch.manual_seed(0)
        samples = torch.distributions.Gamma(1.0, 0.02).sample((400000,)).double()
    assert abs(samples.mean().item() / 0.02 - 1) < 0.01 and abs(samples.std().item() / 0.02 - 1) < 0.01
    torch.manual_seed(0)
    assert abs(torch.distributions.Gamma(1.0, 0.02).sample((400000,)).double().mean().item() / 50 - 1) < 0.01


def testCorrection2InputSize(paperLiquids, authorsCode):
    """3.4, correction 2: mu_in = 0.045 / (A_in x 0.1); every neuron's nonzero input weights average mu_in (the
    authors' fan-in rule)."""
    liquid = paperLiquids[2026]
    assert config.TARGET_INPUT == pytest.approx(0.9 * 0.05 * 1.0)
    assert liquid.metadata["inputWeightMean"] == pytest.approx(0.045 / (1.3 * 0.1))
    isConnected = liquid.inputWeights != 0
    meanOfNeuron = liquid.inputWeights.sum(0) / numpy.maximum(isConnected.sum(0), 1)
    numpy.testing.assert_allclose(meanOfNeuron[isConnected.any(0)], liquid.metadata["inputWeightMean"], rtol = 1e-5)
    assert abs(isConnected.mean() - 0.1) < 0.01                             # P_in = 0.1
    other = construction.paperLiquid(authorsCode, 200, 2.6, 2026)
    numpy.testing.assert_array_equal(other.presynapticNeurons, liquid.presynapticNeurons)   # A_in only scales the input
    numpy.testing.assert_allclose(other.inputWeights * 2, liquid.inputWeights, rtol = 1e-5)


def testPaperLiquidDeterministicFromSeed(authorsCode, paperLiquids):
    again = construction.paperLiquid(authorsCode, 200, 1.3, 69)
    numpy.testing.assert_array_equal(again.weights, paperLiquids[69].weights)
    numpy.testing.assert_array_equal(again.inputWeights, paperLiquids[69].inputWeights)


def oneNeuronPaperLiquid(inputWeight):
    """A paper liquid whose neuron 0 gets inputWeight per step from channel 0 and nothing else."""
    noSynapses = numpy.zeros(0, numpy.int64)
    return Liquid(
        kind = "paper",
        isExcitatory = numpy.ones(1, bool),
        positions = numpy.zeros((1, 3)),
        inputWeights = numpy.array([[inputWeight]]),
        presynapticNeurons = noSynapses,
        postsynapticNeurons = noSynapses,
        synapseTypes = noSynapses,
        weights = numpy.zeros(0)
    )


def testCorrection3Reset():
    """Eqs. 17-19: from rest, input i[t]: u~ = 0.95 u + i, spike when u~ >= 1, u = u~ - 1 (the threshold subtracted
    once per spike). snnTorch's leaky neuron, as the authors' code runs it, tests the threshold on u~ minus the
    previous step's reset once more, so after a step that leaves u above 1 it misses a spike Eqs. 17-19 give."""
    inputs = [2.5, 0.0, 0.0, 1.2, 0.3, 1.5, 1.5, 1.5, 0.0, 0.9]
    simulator = PaperSimulator([oneNeuronPaperLiquid(1.0)], CPU, FLOAT64)
    state = simulator.initialState(1)
    voltage, expectedSpikes, expectedVoltages, spikes, voltages = 0.0, [], [], [], []
    for value in inputs:
        voltageBeforeReset = 0.95 * voltage + value
        spike = 1.0 if voltageBeforeReset >= 1.0 else 0.0
        voltage = voltageBeforeReset - spike
        expectedSpikes.append(spike)
        expectedVoltages.append(voltage)
        spikes.append(float(simulator.step(state, torch.tensor([[value]], dtype = FLOAT64))[0, 0, 0]))
        voltages.append(float(state["voltage"][0, 0, 0]))
    assert spikes == expectedSpikes and voltages == pytest.approx(expectedVoltages, abs = 1e-12)
    assert expectedSpikes[:2] == [1.0, 1.0]           # 2.5 -> spike, u = 1.5; then 1.425 -> spike again
    neuron = snntorch.Leaky(beta = 0.95, threshold = 1.0, reset_mechanism = "subtract", reset_delay = False)
    membrane, snntorchSpikes = torch.zeros(1, dtype = FLOAT64), []
    for value in inputs:
        spike, membrane = neuron(torch.tensor([value], dtype = FLOAT64), membrane)
        snntorchSpikes.append(float(spike))
    assert snntorchSpikes[0] == 1.0 and snntorchSpikes[1] == 0.0          # snnTorch: 1.425 - 1 < 1, no spike


def testPaperSimulatorEqualsEqs16To19(paperLiquids):
    """The simulator against Eqs. 16-19 written out in NumPy (float64), three liquids side by side."""
    generator = numpy.random.default_rng(1)
    inputSpikes = (generator.random((5, 80, 200)) < 0.01).astype(numpy.uint8)
    liquids = list(paperLiquids.values())
    simulator = PaperSimulator(liquids, CPU, FLOAT64)
    windowCounts, _, _ = simulate.runBeats(simulator, torch.from_numpy(inputSpikes), steps = 100)
    for iLiquid, liquid in enumerate(liquids):
        recurrentWeights, beta = construction.paperDenseWeights(liquid), construction.paperBeta(liquid)
        voltage, spikes = numpy.zeros((5, liquid.neuronCount)), numpy.zeros((5, liquid.neuronCount))
        counts = numpy.zeros((5, 32, liquid.neuronCount))
        for iStep in range(100):
            current = (
                (inputSpikes[:, iStep] if iStep < 80 else numpy.zeros((5, 200))) @ liquid.inputWeights
                + spikes @ recurrentWeights
            )
            voltageBeforeReset = beta * voltage + current
            spikes = (voltageBeforeReset >= 1.0).astype(float)
            voltage = voltageBeforeReset - spikes
            counts[:, iStep // 20] += spikes
        numpy.testing.assert_array_equal(windowCounts[iLiquid].numpy(), counts)
        assert counts.sum() > 0


# ---------------------------------------------------------------- Maass's liquid
def testMaassStructure(maassLiquids):
    """Table 3.5"""
    for liquid in maassLiquids.values():
        assert liquid.neuronCount == 135 and liquid.isExcitatory.sum() == 108
        assert sorted(map(tuple, liquid.positions.astype(int).tolist())) == [
            (x, y, z) for x in range(15) for y in range(3) for z in range(3)
        ]
        assert liquid.inputNeuronMask.sum() == 41                                # 30% of 135, all channels
        assert (liquid.inputWeights[:, liquid.inputNeuronMask] > 0).all()
        assert not (liquid.presynapticNeurons == liquid.postsynapticNeurons).any()
        for synapseType, amplitude in enumerate((30, 60, -19, -19)):
            assert (numpy.sign(liquid.weights[liquid.synapseTypes == synapseType]) == numpy.sign(amplitude)).all()
        ratio = (
            liquid.inputWeights[:, ~liquid.isExcitatory & liquid.inputNeuronMask].mean()
            / liquid.inputWeights[:, liquid.isExcitatory & liquid.inputNeuronMask].mean()
        )
        assert 0.4 < ratio < 0.6                                                 # 9 / 18 nA
    oneChannelLiquid = construction.maassLiquid(2026, inputChannels = 1)
    numpy.testing.assert_array_equal(oneChannelLiquid.weights, maassLiquids[2026].weights)                 # same recurrent liquid for any channel count
    numpy.testing.assert_array_equal(oneChannelLiquid.inputNeuronMask, maassLiquids[2026].inputNeuronMask)


def testMaassConnectionProbability():
    """Table 3.5: observed connection frequency by type and distance against C exp(-(d / 2)^2), pooled over 30
    seeds."""
    observedOfCase, expectedOfCase, pairsOfCase = {}, {}, {}
    for seed in range(30):
        liquid = construction.maassLiquid(1000 + seed)
        types = construction.synapseTypesOf(liquid.isExcitatory)
        distances = numpy.sqrt(((liquid.positions[:, None] - liquid.positions[None]) ** 2).sum(-1))
        connected = numpy.zeros((liquid.neuronCount, liquid.neuronCount), bool)
        connected[liquid.presynapticNeurons, liquid.postsynapticNeurons] = True
        offDiagonal = ~numpy.eye(liquid.neuronCount, dtype = bool)
        for synapseType, scale in enumerate((0.3, 0.2, 0.4, 0.1)):
            for distance in (1.0, 2 ** 0.5, 2.0, 5 ** 0.5, 3.0):
                isCase = (types == synapseType) & offDiagonal & numpy.isclose(distances, distance)
                case = (synapseType, distance)
                observedOfCase[case] = observedOfCase.get(case, 0) + connected[isCase].sum()
                pairsOfCase[case] = pairsOfCase.get(case, 0) + isCase.sum()
                expectedOfCase[case] = scale * math.exp(-(distance / 2.0) ** 2)
    for case in observedOfCase:
        probability, pairCount = expectedOfCase[case], pairsOfCase[case]
        assert abs(observedOfCase[case] / pairCount - probability) < 4.5 * math.sqrt(
            probability * (1 - probability) / pairCount
        ), (case, observedOfCase[case] / pairCount, probability)


def testMaassDynamicParametersAndWeights():
    """Table 3.5"""
    utilisationsOfType, depressionsOfType, facilitationsOfType, weightsOfType = (
        {synapseType: [] for synapseType in range(4)} for _ in range(4)
    )
    gains = []
    for seed in range(40):
        liquid = construction.maassLiquid(2000 + seed)
        gains.append(liquid.metadata["maassGain"])
        for synapseType in range(4):
            isType = liquid.synapseTypes == synapseType
            utilisationsOfType[synapseType].append(liquid.utilisations[isType])
            depressionsOfType[synapseType].append(liquid.depressionMilliseconds[isType])
            facilitationsOfType[synapseType].append(liquid.facilitationMilliseconds[isType])
            weightsOfType[synapseType].append(numpy.abs(liquid.weights[isType]))
    for synapseType, name in enumerate(config.SYNAPSE_TYPES):
        utilisations, depressions, facilitations, weights = (
            numpy.concatenate(valuesOfType[synapseType])
            for valuesOfType in (utilisationsOfType, depressionsOfType, facilitationsOfType, weightsOfType)
        )
        assert (utilisations > 0).all() and (utilisations <= 1).all() and (depressions > 0).all()
        assert (facilitations > 0).all()
        for values, mean in (
            (utilisations, config.MAASS_LIQUID["utilisation"][name]),
            (depressions, 1000 * config.MAASS_LIQUID["depressionSeconds"][name]),
            (facilitations, 1000 * config.MAASS_LIQUID["facilitationSeconds"][name])
        ):
            standardError = 0.5 / math.sqrt(len(values))                         # sampling error of a 50% spread
            assert abs(values.mean() / mean - 1) < 4 * standardError + 0.02, (name, values.mean(), mean)
            assert abs(values.std() / mean - 0.5) < 4 * standardError + 0.05
        assert abs(weights.mean() / config.MAASS_BASE_WEIGHT[name] - 1) < 4 / math.sqrt(len(weights)) + 0.01
    assert config.MAASS_BASE_WEIGHT["EE"] == pytest.approx(0.020)
    ratioOfType = {
        synapseType: config.MAASS_BASE_WEIGHT[synapseType] / config.MAASS_BASE_WEIGHT["EE"]
        for synapseType in config.SYNAPSE_TYPES
    }
    assert ratioOfType == pytest.approx(
        {
            "EE": 1,
            "EI": 60 * 0.05 / (30 * 0.5),
            "IE": 19 * 0.25 * 6 / (30 * 0.5 * 3),
            "II": 19 * 0.32 * 6 / (30 * 0.5 * 3)
        }
    )
    assert 4.5 < numpy.median(gains) < 5.5                                       # g ~ 5 is Maass's own scale


def testMaassTimeGrid(maassLiquids):
    """3.9"""
    simulator = MaassSimulator([maassLiquids[2026]], 2.143, 0.0056, 28, CPU, FLOAT64)
    assert simulator.subStepMilliseconds == pytest.approx(1000 / 360 / 28)
    assert abs(simulator.subStepMilliseconds - 0.0992) < 1e-4
    assert (simulator.excitatoryDelay, simulator.otherDelay) == (15, 8)          # 1.5 ms, 0.8 ms
    refractorySteps = simulator.refractorySteps[0, 0].numpy()
    assert set(refractorySteps[maassLiquids[2026].isExcitatory]) == {30}         # 3 ms
    assert set(refractorySteps[~maassLiquids[2026].isExcitatory]) == {20}        # 2 ms
    subStepMilliseconds = simulator.subStepMilliseconds
    assert simulator.membraneDecay == pytest.approx(math.exp(-subStepMilliseconds / 30))
    assert simulator.excitatoryDecay == pytest.approx(math.exp(-subStepMilliseconds / 3))
    assert simulator.inhibitoryDecay == pytest.approx(math.exp(-subStepMilliseconds / 6))
    assert simulator.inputDecay == pytest.approx(math.exp(-subStepMilliseconds / 3))
    assert simulator.backgroundInput / (1 - simulator.membraneDecay) == pytest.approx(0.9)   # the background holds 0.9


def synapsePair(
    utilisation = 0.5,
    depressionMilliseconds = 1100.0,
    facilitationMilliseconds = 50.0,
    weight = 0.02,
    synapseType = 0
):
    """Two neurons; neuron 0 -> neuron 1 with one dynamic synapse."""
    return Liquid(
        kind = "maass",
        isExcitatory = numpy.array([synapseType < 2, synapseType in (0, 2)]),
        positions = numpy.zeros((2, 3)),
        inputWeights = numpy.zeros((1, 2)),
        presynapticNeurons = numpy.array([0]),
        postsynapticNeurons = numpy.array([1]),
        synapseTypes = numpy.array([synapseType]),
        weights = numpy.array([weight if synapseType < 2 else -weight]),
        utilisations = numpy.array([utilisation]),
        depressionMilliseconds = numpy.array([depressionMilliseconds]),
        facilitationMilliseconds = numpy.array([facilitationMilliseconds])
    )


def runWithForcedSpikes(liquid, spikeSubSteps, steps, gain = 1.0, subSteps = 28):
    """Run the pair with neuron 0's spikes forced at the given sub-steps (neuron 1 kept silent); a trace per
    sub-step."""
    simulator = MaassSimulator([liquid], gain, 1.0, subSteps, CPU, FLOAT64)
    state = simulator.initialState(1)
    trace = []
    inputSpikes = torch.zeros(1, 1, dtype = FLOAT64)
    for step in range(steps):
        forcedSpikes = torch.zeros(subSteps, 1, 1, 2, dtype = torch.bool)
        for subStep in spikeSubSteps:
            if step * subSteps <= subStep < (step + 1) * subSteps:
                forcedSpikes[subStep - step * subSteps, 0, 0, 0] = True
        simulator.step(state, inputSpikes, step % simulator.phases, forcedSpikes = forcedSpikes, trace = trace)
    return simulator, trace


def testDynamicSynapse():
    """Section 2.4.3: each spike's push equals w g u_n R_n / U-bar with the recursions, arriving 15 sub-steps later
    (E->E), and the current it feeds integrates to the push."""
    spikeSubSteps = [10, 10 + 2000, 10 + 2600, 10 + 9000]                   # intervals of about 198, 60 and 634 ms
    simulator, trace = runWithForcedSpikes(synapsePair(), spikeSubSteps, 400, gain = 1.7)
    current = numpy.array([entry["excitatoryCurrent"][0, 0, 1].item() for entry in trace])
    decay = simulator.excitatoryDecay
    pushes = (current[1:] - decay * current[:-1]) / (1 - decay)            # the push taken up at each sub-step
    pushes = numpy.concatenate([[current[0] / (1 - decay)], pushes])
    arrivals = [subStep + 15 for subStep in spikeSubSteps]
    assert numpy.allclose(numpy.delete(pushes, arrivals), 0, atol = 1e-12)
    subStepMilliseconds = simulator.subStepMilliseconds
    facilitation, resources, expectedPushes = None, 1.0, []
    for i, arrival in enumerate(arrivals):
        if i == 0:
            facilitation = 0.5
        else:
            interval = (arrival - arrivals[i - 1]) * subStepMilliseconds
            resources = 1 + (resources - facilitation * resources - 1) * math.exp(-interval / 1100.0)
            facilitation = 0.5 + facilitation * (1 - 0.5) * math.exp(-interval / 50.0)
        expectedPushes.append(0.02 * 1.7 * facilitation * resources / 0.5)
    numpy.testing.assert_allclose(pushes[arrivals], expectedPushes, rtol = 1e-10)
    total = current[arrivals[-1]:].sum()                                    # the current's total is the push
    assert total == pytest.approx(pushes[arrivals[-1]], rel = 1e-6)


def testInhibitoryCurrent6MillisecondsAndDelay0Point8Milliseconds():
    simulator, trace = runWithForcedSpikes(synapsePair(synapseType = 2), [5], 30)
    current = numpy.array([entry["inhibitoryCurrent"][0, 0, 1].item() for entry in trace])
    arrival = 5 + 8
    assert current[arrival - 1] == 0 and current[arrival] < 0
    numpy.testing.assert_allclose(
        current[arrival + 1:arrival + 50] / current[arrival:arrival + 49],
        math.exp(-simulator.subStepMilliseconds / 6),
        rtol = 1e-12
    )


def testRefractoryAndReset():
    """3.4: driven hard, an excitatory neuron spikes every 30 sub-steps (3 ms), an inhibitory one every 20 (2 ms),
    and is held at 0.9 in between."""
    noSynapses = numpy.zeros(0, numpy.int64)
    liquid = Liquid(
        kind = "maass",
        isExcitatory = numpy.array([True, False]),
        positions = numpy.zeros((2, 3)),
        inputWeights = numpy.array([[50.0, 50.0]]),
        presynapticNeurons = noSynapses,
        postsynapticNeurons = noSynapses,
        synapseTypes = noSynapses,
        weights = numpy.zeros(0),
        utilisations = numpy.zeros(0),
        depressionMilliseconds = numpy.zeros(0),
        facilitationMilliseconds = numpy.zeros(0)
    )
    simulator = MaassSimulator([liquid], 1.0, 1.0, 28, CPU, FLOAT64)
    state = simulator.initialState(1)
    trace = []
    for step in range(20):
        simulator.step(state, torch.ones(1, 1, dtype = FLOAT64), step % simulator.phases, trace = trace)
    spikes = numpy.array([entry["spikes"][0, 0].numpy() for entry in trace])
    for neuron, refractorySteps in ((0, 30), (1, 20)):
        spikeSubSteps = numpy.flatnonzero(spikes[:, neuron])
        assert len(spikeSubSteps) > 5 and set(numpy.diff(spikeSubSteps)) == {refractorySteps}
        voltages = numpy.array([entry["voltage"][0, 0, neuron].item() for entry in trace])
        for subStep in spikeSubSteps[:-1]:
            numpy.testing.assert_allclose(voltages[subStep:subStep + refractorySteps - 1], 0.9)


def testRestIsAFixedPoint(maassLiquids):
    """Without input, Maass's liquid stays at rest and silent (the background current holds it at 0.9)."""
    simulator = MaassSimulator([maassLiquids[69]], 2.143, 0.0056, 28, CPU, torch.float32)
    _, neuronSpikes, _ = simulate.runBeats(simulator, torch.zeros(2, 10, 200, dtype = torch.uint8), steps = 300)
    assert int(neuronSpikes.sum()) == 0


# ---------------------------------------------------------------- controls (3.7) and stacking (3.9)
def testControlsWithoutConnections(paperLiquids, maassLiquids):
    """3.7"""
    for liquid in (paperLiquids[2026], maassLiquids[2026]):
        control = construction.withoutConnections(liquid)
        assert control.synapseCount == 0 and liquid.synapseCount > 0
        numpy.testing.assert_array_equal(control.inputWeights, liquid.inputWeights)
        numpy.testing.assert_array_equal(control.isExcitatory, liquid.isExcitatory)
        numpy.testing.assert_array_equal(control.positions, liquid.positions)
        assert control.kind == liquid.kind and control.metadata["seed"] == liquid.metadata["seed"]
    generator = numpy.random.default_rng(3)
    inputSpikes = torch.from_numpy((generator.random((4, 60, 200)) < 0.05).astype(numpy.uint8))
    controlCounts = simulate.runBeats(
        MaassSimulator([construction.withoutConnections(maassLiquids[2026])], 2.0, 0.02, 4, CPU),
        inputSpikes,
        steps = 80
    )[0]
    parentCounts = simulate.runBeats(
        MaassSimulator([maassLiquids[2026]], 0.0, 0.02, 4, CPU),
        inputSpikes,
        steps = 80
    )[0]                                # the parent at g = 0
    assert torch.equal(controlCounts, parentCounts) and int(controlCounts.sum()) > 0


def fewestRemovedByTryingEveryOrder(neuronCount, presynapticNeurons, postsynapticNeurons):
    """The exact minimum for a tiny network: the fewest synapses pointing backwards (or onto themselves) over every
    order of the neurons."""
    fewest = len(presynapticNeurons)
    for order in itertools.permutations(range(neuronCount)):
        position = numpy.empty(neuronCount, int)
        position[list(order)] = numpy.arange(neuronCount)
        fewest = min(fewest, int((position[presynapticNeurons] >= position[postsynapticNeurons]).sum()))
    return fewest


def testLoopRemovalOnTinyNetworks():
    """3.7: on 200 random networks of 3 to 7 neurons (self-connections included), the exact solver finds the true
    minimum, and the heuristic leaves no loop, removes nothing needlessly and never fewer than the minimum."""
    generator = numpy.random.default_rng(5)
    heuristicAtMinimum = 0
    for _ in range(200):
        neuronCount = int(generator.integers(3, 8))
        presynapticNeurons, postsynapticNeurons = numpy.nonzero(
            generator.random((neuronCount, neuronCount)) < generator.uniform(0.2, 0.7)
        )
        fewest = fewestRemovedByTryingEveryOrder(neuronCount, presynapticNeurons, postsynapticNeurons)
        exactKeep = loops.minimumLoopFreeSynapses(neuronCount, presynapticNeurons, postsynapticNeurons)
        heuristicKeep = loops.heuristicLoopFreeSynapses(neuronCount, presynapticNeurons, postsynapticNeurons)
        for keep in (exactKeep, heuristicKeep):
            assert loops.isLoopFree(neuronCount, presynapticNeurons[keep], postsynapticNeurons[keep])
            assert loops.removedSynapsesCloseLoops(neuronCount, presynapticNeurons, postsynapticNeurons, keep)
            assert int((~keep).sum()) >= fewest
        assert int((~exactKeep).sum()) == fewest
        heuristicAtMinimum += int((~heuristicKeep).sum()) == fewest
    assert heuristicAtMinimum >= 190


def testControlsWithoutLoops(paperLiquids, maassLiquids):
    """3.7: every parent liquid of the run gets the stored exact minimum (a new exact solve removes as many); the
    control's neurons and input are the parent's, its synapses the parent's kept ones with their types, weights and
    dynamics; it has no loop, and every removed synapse would close one if put back; it runs as the parent with the
    removed synapses at weight 0."""
    for liquid in list(paperLiquids.values()) + list(maassLiquids.values()):
        control = construction.withoutLoops(liquid)
        keep, method = loops.keptSynapses(liquid.neuronCount, liquid.presynapticNeurons, liquid.postsynapticNeurons)
        assert method == "stored exact minimum" and control.metadata["loopRemoval"] == method
        exactKeep = loops.minimumLoopFreeSynapses(
            liquid.neuronCount,
            liquid.presynapticNeurons,
            liquid.postsynapticNeurons
        )
        fewest = int((~exactKeep).sum())
        assert control.metadata["removedSynapses"] == int((~keep).sum()) == fewest > 0
        assert control.synapseCount == liquid.synapseCount - fewest
        assert loops.isLoopFree(control.neuronCount, control.presynapticNeurons, control.postsynapticNeurons)
        assert loops.removedSynapsesCloseLoops(
            liquid.neuronCount,
            liquid.presynapticNeurons,
            liquid.postsynapticNeurons,
            keep
        )
        for field in ("inputWeights", "isExcitatory", "positions"):
            numpy.testing.assert_array_equal(getattr(control, field), getattr(liquid, field))
        synapseFields = ["presynapticNeurons", "postsynapticNeurons", "synapseTypes", "weights"]
        if liquid.utilisations is not None:
            synapseFields += ["utilisations", "depressionMilliseconds", "facilitationMilliseconds"]
        for field in synapseFields:
            numpy.testing.assert_array_equal(getattr(control, field), getattr(liquid, field)[keep])
        assert control.kind == liquid.kind and control.metadata["seed"] == liquid.metadata["seed"]
    generator = numpy.random.default_rng(3)
    inputSpikes = torch.from_numpy((generator.random((4, 60, 200)) < 0.05).astype(numpy.uint8))
    for liquid in (paperLiquids[2026], maassLiquids[2026]):
        keep = loops.keptSynapses(liquid.neuronCount, liquid.presynapticNeurons, liquid.postsynapticNeurons)[0]
        silencedParent = dataclasses.replace(liquid, weights = numpy.where(keep, liquid.weights, 0.0))
        controlCounts, parentCounts = (
            simulate.runBeats(
                simulate.makeSimulator(
                    [version],
                    CPU,
                    gains = 2.0 if liquid.kind == "maass" else 1.0,
                    dataType = FLOAT64,
                    **({"inputSizes": 0.02, "subSteps": 4} if liquid.kind == "maass" else {})
                ),
                inputSpikes,
                steps = 80
            )[0]
            for version in (construction.withoutLoops(liquid), silencedParent)
        )
        assert torch.equal(controlCounts, parentCounts) and int(controlCounts.sum()) > 0


def testStoredRemovalNeedsTheSameSynapses(maassLiquids):
    """A network whose synapses differ from a stored one (here one synapse fewer) is not given the stored removal:
    it gets the heuristic."""
    liquid = maassLiquids[69]
    presynapticNeurons, postsynapticNeurons = liquid.presynapticNeurons[1:], liquid.postsynapticNeurons[1:]
    keep, method = loops.keptSynapses(liquid.neuronCount, presynapticNeurons, postsynapticNeurons)
    assert method == "heuristic"
    assert loops.isLoopFree(liquid.neuronCount, presynapticNeurons[keep], postsynapticNeurons[keep])


def testStackingEqualsSeparateRuns(paperLiquids, maassLiquids):
    """3.9: liquids side by side give exactly the spikes each gives alone; a beat's result does not depend on the
    other beats of its batch."""
    generator = numpy.random.default_rng(4)
    inputSpikes = torch.from_numpy((generator.random((6, 120, 200)) < 0.02).astype(numpy.uint8))
    gains, inputSizes = [2.0, 3.0, 2.5], [0.03, 0.03, 0.04]
    for makeSimulator, liquids in (
        (lambda stacked: PaperSimulator(stacked, CPU), list(paperLiquids.values())),
        (lambda stacked: MaassSimulator(stacked, gains, inputSizes, 4, CPU), list(maassLiquids.values()))
    ):
        together = simulate.runBeats(makeSimulator(liquids), inputSpikes, steps = 140)[0]
        for i, liquid in enumerate(liquids):
            if liquids[0].kind == "paper":
                alone = simulate.runBeats(PaperSimulator([liquid], CPU), inputSpikes, steps = 140)[0]
            else:
                alone = simulate.runBeats(
                    MaassSimulator([liquid], gains[i], inputSizes[i], 4, CPU),
                    inputSpikes,
                    steps = 140
                )[0]
            assert torch.equal(together[i], alone[0])
        oneBeat = simulate.runBeats(makeSimulator(liquids), inputSpikes[2:3], steps = 140)[0]
        assert torch.equal(oneBeat[:, 0], together[:, 2])
        assert int(together.sum()) > 0


@pytest.mark.skipif(not torch.cuda.is_available(), reason = "needs a CUDA GPU (on your list)")
def testCUDAGraphsEqualPlainLoopGPU(paperLiquids, maassLiquids):
    """On the GPU: graph replay gives the plain loop's spikes, bit for bit, for both liquids at run settings."""
    device = torch.device("cuda")
    generator = numpy.random.default_rng(5)
    inputSpikes = torch.from_numpy((generator.random((64, 300, 200)) < 0.01).astype(numpy.uint8)).to(device)
    for simulator in (
        PaperSimulator(list(paperLiquids.values()), device),
        MaassSimulator(list(maassLiquids.values()), 2.143, 0.0056, 28, device)
    ):
        plain = simulate.runBeats(
            simulator,
            inputSpikes,
            steps = 320,
            runner = StepRunner(simulator, 64, 200, graphs = False)
        )[0]
        replayed = simulate.runBeats(
            simulator,
            inputSpikes,
            steps = 320,
            runner = StepRunner(simulator, 64, 200, graphs = True)
        )[0]
        assert torch.equal(plain, replayed)
