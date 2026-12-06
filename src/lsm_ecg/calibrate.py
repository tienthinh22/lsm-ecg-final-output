"""Maass's liquid on the ECG (3.4): its input size and gain, set on DS1 beats without labels; the memory test of
[5, Figs. 4-5] at Maass's scaling and at M1's settings (3.4); the forgetting time (4.8.1)."""
import math

import numpy
import torch

from lsm_ecg.config import config
from lsm_ecg.encode.stream_encoder import StreamEncoder
from lsm_ecg.liquids import construction
from lsm_ecg.simulate.maass_simulator import MaassSimulator
from lsm_ecg.simulate.step_runner import StepRunner

SAMPLE_MILLISECONDS = 1000.0 / config.SAMPLING_RATE


# ---------------------------------------------------------------- inputs
def jitter(spikes, generator, standardDeviationMilliseconds = config.JITTER_MILLISECONDS):
    """Each spike moved by a Gaussian amount (SD 4 ms), rounded to the nearest sample; moved outside: dropped."""
    stepCount, channelCount = spikes.shape
    jittered = numpy.zeros((stepCount, channelCount), numpy.uint8)
    spikeSteps, spikeChannels = numpy.nonzero(spikes)
    repeats = spikes[spikeSteps, spikeChannels].astype(int)
    spikeSteps, spikeChannels = numpy.repeat(spikeSteps, repeats), numpy.repeat(spikeChannels, repeats)
    movedSteps = spikeSteps + numpy.rint(
        generator.normal(0, standardDeviationMilliseconds / SAMPLE_MILLISECONDS, len(spikeSteps))
    ).astype(int)
    inside = (movedSteps >= 0) & (movedSteps < stepCount)
    numpy.add.at(jittered, (movedSteps[inside], spikeChannels[inside]), 1)
    return jittered


def rankSets(spikesOf, beatCount, calibrationBeatCount, generalisationCopies, seed = 1):
    """The rank measure's inputs: calibrationBeatCount different beats (kernel quality) and generalisationCopies
    jittered copies of each of 4 more beats (generalisation), drawn without labels from beatCount.
    spikesOf(rows) -> (len, T, C) uint8."""
    generator = numpy.random.default_rng([seed, 51])
    picked = numpy.sort(generator.choice(beatCount, calibrationBeatCount + config.GENERALISATION_BEATS, replace = False))
    permuted = generator.permutation(picked)
    kernelQualityRows = numpy.sort(permuted[:calibrationBeatCount])
    generalisationRows = numpy.sort(permuted[calibrationBeatCount:])
    baseSpikes = spikesOf(generalisationRows)
    generalisationSpikes = numpy.stack(
        [
            jitter(baseSpikes[iBeat], numpy.random.default_rng([seed, 31, iBeat, iCopy]))
            for iBeat in range(config.GENERALISATION_BEATS)
            for iCopy in range(generalisationCopies)
        ]
    )
    return {
        "kernelQuality": spikesOf(kernelQualityRows),
        "generalisation": generalisationSpikes,
        "kernelQualityRows": kernelQualityRows,
        "generalisationRows": generalisationRows
    }


def poissonTrains(trainCount, stepCount, rateHertz, seed, stream):
    """Poisson trains of stepCount samples on one channel: spike counts per sample (Maass's own input)."""
    return numpy.random.default_rng([seed, stream]).poisson(
        rateHertz * SAMPLE_MILLISECONDS / 1000.0,
        (trainCount, stepCount, 1)
    ).astype(numpy.uint8)


def startVoltages(neuronCount, seed, stream, inputCount):
    """Starting voltages uniform between rest (0.9) and the threshold, per input, from (seed, stream, input)."""
    return numpy.stack(
        [
            numpy.random.default_rng([int(seed), int(stream), i]).uniform(config.REST_LEVEL, 1.0, neuronCount)
            for i in range(inputCount)
        ]
    )


# ---------------------------------------------------------------- running inputs
@torch.no_grad()
def runInputs(simulator, inputs, voltages, stepCount, readStep = None, batchSize = 1000):
    """Each input from its starting voltages ((L, n, N)) for stepCount steps. Returns the spikes of every neuron over
    the steps (L, n, N), and the 30 ms-filtered state at the end of step readStep (L, n, N) if readStep is set."""
    liquidCount, inputCount = simulator.liquidCount, len(inputs)
    counts = numpy.zeros((liquidCount, inputCount, simulator.neuronCount))
    states = numpy.zeros((liquidCount, inputCount, simulator.neuronCount)) if readStep is not None else None
    for start in range(0, inputCount, batchSize):
        batchInputs = torch.as_tensor(inputs[start:start + batchSize], device = simulator.device)
        runner = StepRunner(
            simulator,
            len(batchInputs),
            batchInputs.shape[2],
            startVoltages = voltages[:, start:start + batchSize],
            filtered = readStep is not None
        )
        batchCounts = torch.zeros(
            liquidCount,
            len(batchInputs),
            simulator.neuronCount,
            device = simulator.device,
            dtype = torch.float64
        )
        for i in range(stepCount):
            batchCounts += runner.step(batchInputs[:, i] if i < batchInputs.shape[1] else None)
            if i == readStep:
                states[:, start:start + len(batchInputs)] = runner.state["filteredSpikes"].double().cpu().numpy()
        counts[:, start:start + len(batchInputs)] = batchCounts.cpu().numpy()
    return counts, states


def maassSimulator(liquids, gains, inputSize, settings, device):
    return MaassSimulator(liquids, gains, inputSize, settings.subSteps, device)


def inputRate(liquids, inputSize, inputs, settings, device, stream = 5):
    """Mean rate (Hz) of the input-receiving neurons with the internal connections off, over the steps of each input
    (577; 641 for latency coding), averaged over the liquids (seeds)."""
    controls = [construction.withoutConnections(liquid) for liquid in liquids]
    voltages = numpy.stack(
        [startVoltages(liquid.neuronCount, liquid.metadata["seed"], stream, len(inputs)) for liquid in liquids]
    )
    stepCount = inputs.shape[1]
    counts, _ = runInputs(maassSimulator(controls, 0.0, inputSize, settings, device), inputs, voltages, stepCount)
    rates = [
        counts[i][:, liquid.inputNeuronMask].mean() / (stepCount * SAMPLE_MILLISECONDS / 1000.0) for i,
        liquid in enumerate(liquids)
    ]
    return float(numpy.mean(rates))


def bisectInputSize(liquids, inputs, targetHertz, settings, device, log = print, iterations = 40):
    """The input size at which the input-receiving neurons fire at targetHertz (within 1%), by bisection on a log
    scale; the rate grows with the input size."""
    low, high = 0.0, 0.05
    highRate = inputRate(liquids, high, inputs, settings, device)
    while highRate < targetHertz:
        low, high = high, high * 2
        highRate = inputRate(liquids, high, inputs, settings, device)
        if high > 1e3:
            raise RuntimeError(f"input calibration: {highRate:.2f} Hz < {targetHertz:.2f} Hz even at input size {high}")
    best, bestRate = high, highRate
    for _ in range(iterations):
        middle = math.sqrt(low * high) if low > 0 else high / 2
        rate = inputRate(liquids, middle, inputs, settings, device)
        if abs(rate - targetHertz) < abs(bestRate - targetHertz):
            best, bestRate = middle, rate
        if abs(rate - targetHertz) <= config.RATE_TOLERANCE * targetHertz:
            break
        low, high = (middle, high) if rate < targetHertz else (low, middle)
    log(f"    input size {best:.5g}: input neurons {bestRate:.3f} Hz (Maass's {targetHertz:.3f} Hz)")
    return float(best), float(bestRate)


# ---------------------------------------------------------------- the rank measure and the gain rule
def effectiveRank(states):
    """The rank of a matrix of states (rows: inputs), as the effective rank (Roy and Vetterli): exp of the entropy
    of the normalised singular values of the centred matrix; 0 for a matrix of equal rows."""
    states = numpy.asarray(states, numpy.float64)
    singularValues = numpy.linalg.svd(states - states.mean(0, keepdims = True), compute_uv = False)
    if singularValues.sum() <= 0:
        return 0.0
    shares = singularValues / singularValues.sum()
    shares = shares[shares > 0]
    return float(numpy.exp(-(shares * numpy.log(shares)).sum()))


def rankMeasure(liquids, gains, inputSize, sets, settings, device, maximumRows = 3e7):
    """Kernel quality minus generalisation rank of every liquid at every g (Section 2.4.4): states (spikes filtered
    with 30 ms) at R + 300 ms, from starting voltages between rest and threshold. Every (liquid, g) is one block of
    one stacked run. Returns {(seed, g): {sep, gen, gap, rate_hz}}."""
    pairs = [(liquid, float(gain)) for gain in gains for liquid in liquids]
    measureOfPair = {}
    pairsPerRun = max(
        1,
        int(
            maximumRows // max(
                1,
                (len(sets["kernelQuality"]) + len(sets["generalisation"]))
                * max(liquid.synapseCount for liquid in liquids)
            )
        )
    )
    for start in range(0, len(pairs), pairsPerRun):
        group = pairs[start:start + pairsPerRun]
        simulator = maassSimulator(
            [liquid for liquid, _ in group],
            [gain for _, gain in group],
            inputSize,
            settings,
            device
        )
        resultOfSet = {}
        for setName, stream in (("kernelQuality", 1), ("generalisation", 2)):
            inputs = sets[setName]
            voltages = numpy.stack(
                [startVoltages(liquid.neuronCount, liquid.metadata["seed"], stream, len(inputs)) for liquid, _ in group]
            )
            resultOfSet[setName] = runInputs(
                simulator,
                inputs,
                voltages,
                config.STATE_READ_SAMPLE + 1,
                readStep = config.STATE_READ_SAMPLE
            )
        for i, (liquid, gain) in enumerate(group):
            kernelQuality = effectiveRank(resultOfSet["kernelQuality"][1][i])
            generalisation = effectiveRank(resultOfSet["generalisation"][1][i])
            rate = resultOfSet["kernelQuality"][0][i].mean() / (
                (config.STATE_READ_SAMPLE + 1) * SAMPLE_MILLISECONDS / 1000.0
            )
            measureOfPair[(liquid.metadata["seed"], gain)] = {
                "sep": kernelQuality,
                "gen": generalisation,
                "gap": kernelQuality - generalisation,
                "rate_hz": float(rate)
            }
    return measureOfPair

def chooseGain(gapsOfGain):
    """gapsOfGain: {g: [gap of each seed]}. Among g > 0: the largest mean gap wins; a g whose mean is at least the
    best mean minus its standard error over the seeds is tied with it (the one-standard-error rule), and the smallest
    tied g is taken (3.4). Returns (chosen, best)."""
    candidates = sorted(gain for gain in gapsOfGain if gain > 0)
    meanOfGain = {gain: float(numpy.mean(gapsOfGain[gain])) for gain in candidates}
    best = max(candidates, key = lambda gain: (meanOfGain[gain], -gain))
    bestGaps = numpy.asarray(gapsOfGain[best], numpy.float64)
    standardError = float(bestGaps.std(ddof = 1) / numpy.sqrt(len(bestGaps))) if len(bestGaps) > 1 else 0.0
    threshold = meanOfGain[best] - standardError - 1e-12 * max(1.0, abs(meanOfGain[best]))
    return min(gain for gain in candidates if meanOfGain[gain] >= threshold), best

def gainSweep(liquids, inputSize, sets, settings, device, log = print):
    """The grid 0, 0.1, 0.3, 1, 3, ..., 1000 (SMOKE: fewer), then g* x 1.4^k (k = -3..3) around the best g*."""
    rowOfGain = {}

    def measure(gains, stage):
        newGains = [gain for gain in gains if gain not in rowOfGain]
        if not newGains:
            return
        measureOfPair = rankMeasure(liquids, newGains, inputSize, sets, settings, device)
        for gain in newGains:
            perSeed = [measureOfPair[(liquid.metadata["seed"], gain)] for liquid in liquids]
            rowOfGain[gain] = {
                "g": gain,
                "stage": stage,
                "gap_seeds": [seedMeasure["gap"] for seedMeasure in perSeed],
                **{
                    key: float(numpy.mean([seedMeasure[key] for seedMeasure in perSeed]))
                    for key in ("sep", "gen", "gap", "rate_hz")
                }
            }
            log(
                f"    g = {gain:<9.4g} kernel quality {rowOfGain[gain]['sep']:.2f}, generalisation "
                f"{rowOfGain[gain]['gen']:.2f}, difference {rowOfGain[gain]['gap']:.2f}, "
                f"{rowOfGain[gain]['rate_hz']:.2f} Hz"
            )
    measure([float(gain) for gain in settings.coarseGains], "grid")
    _, best = chooseGain({gain: row["gap_seeds"] for gain, row in rowOfGain.items()})
    measure(
        [
            best * config.FINE_GAIN_FACTOR ** power for power in range(
                -settings.fineGainSteps,
                settings.fineGainSteps + 1
            ) if power
        ],
        "fine"
    )
    chosen, best = chooseGain({gain: row["gap_seeds"] for gain, row in rowOfGain.items()})
    return chosen, best, [rowOfGain[gain] for gain in sorted(rowOfGain)]


def calibrate(beatsSpikes, beatCount, inputChannels, settings, device, log = print):
    """Maass's two numbers for one front end, from DS1 beats without labels (3.4): (1) the input size at which the
    input-receiving neurons fire on the ECG at the rate they fire on Maass's own input (20 Hz Poisson, his input size
    0.12, internal connections off); (2) the gain g by the rank measure. beatsSpikes(rows) -> the front end's encoded
    DS1 beats, inputChannels channels (the liquid's recurrent synapses do not depend on them)."""
    seeds = list(settings.seeds)
    oneChannelLiquids = [construction.maassLiquid(seed, inputChannels = 1) for seed in seeds]
    maassInput = poissonTrains(
        settings.calibrationBeats,
        config.SEGMENT_LENGTH,
        config.MAASS_LIQUID["inputRateHertz"],
        1,
        61
    )
    targetRate = inputRate(oneChannelLiquids, config.MAASS_INPUT_PER_SPIKE, maassInput, settings, device)
    log(f"  Maass's input-receiving neurons on his own input: {targetRate:.3f} Hz")
    sets = rankSets(beatsSpikes, beatCount, settings.calibrationBeats, settings.generalisationCopies)
    liquids = [construction.maassLiquid(seed, inputChannels) for seed in seeds]
    rateAtMaassSize = inputRate(liquids, config.MAASS_INPUT_PER_SPIKE, sets["kernelQuality"], settings, device)
    inputSize, rate = bisectInputSize(liquids, sets["kernelQuality"], targetRate, settings, device, log)
    chosen, best, rows = gainSweep(liquids, inputSize, sets, settings, device, log)
    return {
        "input_scale": inputSize,
        "input_neuron_rate_hz": rate,
        "input_neuron_rate_maass_hz": targetRate,
        "input_neuron_rate_at_maass_size_hz": rateAtMaassSize,
        "input_scale_maass": config.MAASS_INPUT_PER_SPIKE,
        "g": {str(seed): chosen for seed in seeds},
        "best_g": best,
        "sweep": rows,
        "g_maass": {str(liquid.metadata["seed"]): liquid.metadata["maassGain"] for liquid in liquids},
        "seeds": seeds,
        "input_channels": int(inputChannels),
        "n_sub": settings.subSteps,
        "cal_beats": settings.calibrationBeats,
        "gen_copies": settings.generalisationCopies,
        "sep_rows": sets["kernelQualityRows"].tolist(),
        "gen_rows": sets["generalisationRows"].tolist()
    }


# ---------------------------------------------------------------- the memory test of [5, Figs. 4-5]
def segmentInputs(seed, inputCount, rateHertz, channels, poissonCounts):
    """Four 250 ms segments, each one of two templates (Poisson trains on each channel), the whole input jittered by
    4 ms. Labels: which template, per segment. M1's version thins one draw (rateHertz sets the spike probability)."""
    parameters = config.MEMORY_TEST
    generator = numpy.random.default_rng([seed, 71])
    segmentSteps = int(round(parameters["segmentMilliseconds"] / SAMPLE_MILLISECONDS))
    if poissonCounts:
        templates = generator.poisson(
            rateHertz * SAMPLE_MILLISECONDS / 1000.0,
            (parameters["segments"], 2, segmentSteps, channels)
        ).astype(numpy.uint8)
    else:
        templates = (
            generator.random((parameters["segments"], 2, segmentSteps, channels))
            < rateHertz * SAMPLE_MILLISECONDS / 1000.0
        ).astype(numpy.uint8)
    labels = numpy.random.default_rng([seed, 73]).integers(0, 2, (inputCount, parameters["segments"]))
    inputs = numpy.zeros((inputCount, parameters["segments"] * segmentSteps, channels), numpy.uint8)
    for i in range(inputCount):
        inputs[i] = jitter(
            numpy.concatenate([templates[segment, labels[i, segment]] for segment in range(parameters["segments"])]),
            numpy.random.default_rng([seed, 72, i])
        )
    return inputs, labels


def segmentTask(liquid, gain, inputSize, inputs, labels, trainingCount, settings, device):
    """With and without the liquid's loops ("on", and "off": construction.withoutLoops, as the controls): a
    least-squares readout (+-1 targets) of the 30 ms-filtered state at the end of the input, per segment, trained on
    the first trainingCount inputs; accuracy on the rest (oldest segment first) and the liquid's mean rate."""
    resultOfVersion = {}
    stepCount = inputs.shape[1]
    voltages = startVoltages(liquid.neuronCount, liquid.metadata["seed"], 4, len(inputs))[None]
    for versionName, version in (("on", liquid), ("off", construction.withoutLoops(liquid))):
        counts, states = runInputs(
            maassSimulator([version], gain, inputSize, settings, device),
            inputs,
            voltages,
            stepCount,
            readStep = stepCount - 1
        )
        statesWithBias = numpy.hstack([states[0], numpy.ones((len(inputs), 1))])
        accuracies = []
        for segment in range(labels.shape[1]):
            readoutWeights = numpy.linalg.lstsq(
                statesWithBias[:trainingCount],
                2.0 * labels[:trainingCount, segment] - 1,
                rcond = None
            )[0]
            accuracies.append(
                float(
                    (
                        (statesWithBias[trainingCount:] @ readoutWeights >= 0) == (labels[trainingCount:, segment] == 1)
                    ).mean()
                )
            )
        resultOfVersion[versionName] = {
            "accuracy_per_segment_oldest_first": accuracies,
            "rate_hz": float(
                counts.sum() / (len(inputs) * version.neuronCount * stepCount * SAMPLE_MILLISECONDS / 1000.0)
            )
        }
    return resultOfVersion


def templateRate(liquid, gain, inputSize, targetHertz, settings, device, inputCount = 200, iterations = 14):
    """The template rate (Hz per channel) at which the liquid, with its connections, fires at targetHertz: bisection
    on a log scale over 0.05 .. 200 Hz."""
    low, high, best = math.log(0.05), math.log(200.0), None
    for _ in range(iterations):
        middle = 0.5 * (low + high)
        inputs, _ = segmentInputs(
            liquid.metadata["seed"],
            inputCount,
            math.exp(middle),
            config.MEMORY_TEST["channels"],
            False
        )
        counts, _ = runInputs(
            maassSimulator([liquid], gain, inputSize, settings, device),
            inputs,
            startVoltages(liquid.neuronCount, liquid.metadata["seed"], 4, inputCount)[None],
            inputs.shape[1]
        )
        rate = float(counts.sum() / (inputCount * liquid.neuronCount * inputs.shape[1] * SAMPLE_MILLISECONDS / 1000.0))
        if best is None or abs(rate - targetHertz) < abs(best[1] - targetHertz):
            best = (math.exp(middle), rate)
        if abs(rate - targetHertz) <= 0.02 * targetHertz:
            break
        low, high = (middle, high) if rate < targetHertz else (low, middle)
    return best


def memoryTest(calibration, m1Rates, settings, device, log = print):
    """The task of [5, Figs. 4-5] on our build of Maass's liquid, every seed, with and without its loops (the
    controls' version): at Maass's own scaling (his gain per seed, input size 0.12, one 20 Hz Poisson channel), and at M1's
    settings (the calibrated g and input size, 200 channels, template rate giving the liquid its DS1 rate in M1)."""
    trainingCount, testCount = settings.memoryTestSizes
    result = {
        "segments": config.MEMORY_TEST["segments"],
        "segment_ms": config.MEMORY_TEST["segmentMilliseconds"],
        "train": trainingCount,
        "test": testCount,
        "seeds": {},
        "maass_scale": {}
    }
    for seed in settings.seeds:
        oneChannelLiquid = construction.maassLiquid(seed, inputChannels = 1)
        inputs, labels = segmentInputs(seed, trainingCount + testCount, config.MAASS_LIQUID["inputRateHertz"], 1, True)
        taskResult = segmentTask(
            oneChannelLiquid,
            oneChannelLiquid.metadata["maassGain"],
            config.MAASS_INPUT_PER_SPIKE,
            inputs,
            labels,
            trainingCount,
            settings,
            device
        )
        result["maass_scale"][str(seed)] = {
            "g": oneChannelLiquid.metadata["maassGain"],
            "input_size": config.MAASS_INPUT_PER_SPIKE,
            **taskResult
        }
        liquid = construction.maassLiquid(seed)
        gain, inputSize = float(calibration["g"][str(seed)]), float(calibration["input_scale"])
        rate, bisectionRate = templateRate(
            liquid,
            gain,
            inputSize,
            m1Rates[str(seed)],
            settings,
            device,
            inputCount = 16 if settings.smoke else 200
        )
        inputs, labels = segmentInputs(seed, trainingCount + testCount, rate, config.MEMORY_TEST["channels"], False)
        taskResult = segmentTask(liquid, gain, inputSize, inputs, labels, trainingCount, settings, device)
        result["seeds"][str(seed)] = {"on": taskResult["on"], "off": taskResult["off"]}
        result["m1_settings"] = result.get("m1_settings", {})
        result["m1_settings"][str(seed)] = {
            "g": gain,
            "input_size": inputSize,
            "target_rate_hz": m1Rates[str(seed)],
            "template_rate_hz": rate,
            "bisection_rate_hz": bisectionRate
        }
        maassScale = result["maass_scale"][str(seed)]
        log(
            f"  memory test seed {seed}: Maass's scale on "
            f"{numpy.round(maassScale['on']['accuracy_per_segment_oldest_first'], 3).tolist()}"
            f" off {numpy.round(maassScale['off']['accuracy_per_segment_oldest_first'], 3).tolist()}; "
            f"M1's settings on {numpy.round(taskResult['on']['accuracy_per_segment_oldest_first'], 3).tolist()} "
            f"off {numpy.round(taskResult['off']['accuracy_per_segment_oldest_first'], 3).tolist()}"
        )
    return result


# ---------------------------------------------------------------- the forgetting time (4.8.1)
@torch.no_grad()
def forgettingTime(liquids, gains, inputSize, signals, settings, device, blockSteps = 4096, log = print):
    """For each record of `signals` (normalised DS1 records) and each start t0 of settings.forgettingTime: a warm
    copy streamed from warmSeconds before t0 and a cold copy at rest until t0 (silent input) get identical input from
    t0 on; the forgetting time is how long after t0 until their spikes (every neuron, every sample) are identical for
    the rest of the testSeconds window. All seeds side by side (liquids) and all runs side by side (rows)."""
    parameters = settings.forgettingTime
    warmSteps = int(parameters["warmSeconds"] * config.SAMPLING_RATE)
    testSteps = int(parameters["testSeconds"] * config.SAMPLING_RATE)
    runs = [
        (recordIndex, int(startSecond * config.SAMPLING_RATE)) for recordIndex in range(len(signals))
        for startSecond in parameters["startSeconds"]
        if startSecond * config.SAMPLING_RATE + testSteps <= len(signals[recordIndex])
        and startSecond * config.SAMPLING_RATE - warmSteps >= 0
    ]
    runCount = len(runs)
    if not runCount:
        raise RuntimeError("forgetting time: no record is long enough")
    streamEncoder = StreamEncoder(
        signals,
        [recordIndex for recordIndex, _ in runs] * 2,
        [startStep - warmSteps for _, startStep in runs] * 2,
        device
    )
    simulator = maassSimulator(liquids, gains, inputSize, settings, device)
    runner = StepRunner(simulator, 2 * runCount, config.MULTITHRESHOLD_LEVELS)
    liquidCount, neuronCount = simulator.liquidCount, simulator.neuronCount
    lastDifference = numpy.full((liquidCount, runCount), -1)
    differingShare = numpy.zeros((liquidCount, parameters["testSeconds"]))
    for first in range(0, warmSteps + testSteps, blockSteps):
        end = min(first + blockSteps, warmSteps + testSteps)
        inputSpikes = streamEncoder(first, end)
        if first < warmSteps:
            inputSpikes[runCount:, :max(0, min(end, warmSteps) - first)] = 0     # the cold copy is silent before t0
        blockSpikes = torch.stack([runner.step(inputSpikes[:, i]).to(torch.uint8) for i in range(end - first)], 2)                                             # (L, 2K, end - first, N)
        silentSteps = max(0, min(end, warmSteps) - first)
        if silentSteps and bool(blockSpikes[:, runCount:, :silentSteps].any()):
            raise RuntimeError("the cold copy spiked during its silence: it is not at rest at t0")
        if end > warmSteps:
            differs = blockSpikes[:, :runCount, silentSteps:] != blockSpikes[:, runCount:, silentSteps:]   # (L, K, steps, N)
            stepsAfterStart = numpy.arange(first + silentSteps, end) - warmSteps
            anyDiffers = differs.any(-1).cpu().numpy()                           # (L, K, steps)
            for iLiquid in range(liquidCount):
                for iRun in range(runCount):
                    differingSteps = numpy.flatnonzero(anyDiffers[iLiquid, iRun])
                    if len(differingSteps):
                        lastDifference[iLiquid, iRun] = stepsAfterStart[differingSteps[-1]]
            sharePerStep = differs.sum((1, 3)).double().cpu().numpy() / (runCount * neuronCount * config.SAMPLING_RATE)   # (L, steps)
            for i in range(liquidCount):
                numpy.add.at(differingShare[i], stepsAfterStart // config.SAMPLING_RATE, sharePerStep[i])
    result = {
        "starts_s": list(parameters["startSeconds"]),
        "warm_s": parameters["warmSeconds"],
        "test_s": parameters["testSeconds"],
        "runs_per_seed": runCount,
        "seeds": {}
    }
    allTimes = []
    for i, liquid in enumerate(liquids):
        merged = lastDifference[i] < testSteps - config.SAMPLING_RATE     # a difference in the window's last second: not merged
        times = numpy.where(merged, (lastDifference[i] + 1) / config.SAMPLING_RATE, numpy.inf)
        allTimes += list(times)
        result["seeds"][str(liquid.metadata["seed"])] = {
            "times_s": [None if not numpy.isfinite(value) else float(value) for value in times],
            "not_merged": int((~merged).sum()),
            "median_s": float(numpy.median(times)) if merged.all() else None,
            "p90_s": float(numpy.percentile(times, 90)) if merged.all() else None,
            "max_s": float(times.max()) if merged.all() else None,
            "share_differing_by_second": differingShare[i].tolist()
        }
        seedResult = result["seeds"][str(liquid.metadata["seed"])]
        log(
            f"  forgetting time seed {liquid.metadata['seed']}: median {seedResult['median_s']} s, "
            f"longest {seedResult['max_s']} s, not merged {int((~merged).sum())} of {runCount}"
        )
    result["median_all_s"] = float(numpy.median(allTimes)) if numpy.all(numpy.isfinite(allTimes)) else None
    return result
