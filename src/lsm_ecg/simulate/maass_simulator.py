"""Maass's liquid in our simulator (3.9): n sub-steps per sample (h = 1 / (360 n) s), in this order each sub-step:
    1. dynamic synapses: resources recover (R <- 1 - (1 - R) e^(-h/D)), facilitation fades (u <- u e^(-h/F)); a
       spike that left its presynaptic neuron `delay` sub-steps ago arrives: u <- u + U (1 - u), push = w g u R / U-bar,
       R <- R - u R (Section 2.4.3)
    2. currents decay by e^(-h/tau) (3 ms from E, 6 ms from I, 3 ms from the input) and take up (1 - e^(-h/tau)) x
       the pushes, so a current's total equals its push; the input of a sample enters in its first sub-step
    3. voltage: v <- e^(-h/30 ms) v + currents + background (holds v at 0.9); held during the refractory period
    4. threshold v >= 1 outside the refractory period; reset to 0.9; refractory for 3 ms (E) or 2 ms (I)
Units: the threshold is 1. Several liquids run side by side as a leading dimension of every tensor; the beats or
streams are the batch dimension."""
import math

import numpy
import torch

from lsm_ecg.config import config
from lsm_ecg import utilities


class MaassSimulator:
    kind = "maass"

    def __init__(self, liquids, gains, inputSizes, subSteps, device, dataType = torch.float32):
        parameters = config.MAASS_LIQUID
        self.device, self.dataType, self.liquidCount, self.neuronCount, self.subSteps = (
            device,
            dataType,
            len(liquids),
            liquids[0].neuronCount,
            int(subSteps)
        )
        subStepMilliseconds = 1000.0 / config.SAMPLING_RATE / subSteps
        self.subStepMilliseconds = subStepMilliseconds
        self.membraneDecay = math.exp(-subStepMilliseconds / parameters["membraneTimeMilliseconds"])
        self.backgroundInput = config.REST_LEVEL * (1.0 - self.membraneDecay)
        self.excitatoryDecay = math.exp(-subStepMilliseconds / parameters["synapticTimeMilliseconds"]["E"])
        self.inhibitoryDecay = math.exp(-subStepMilliseconds / parameters["synapticTimeMilliseconds"]["I"])
        self.inputDecay = math.exp(-subStepMilliseconds / parameters["inputTimeMilliseconds"])
        self.stateFilterDecay = math.exp(-subStepMilliseconds / config.STATE_FILTER_MILLISECONDS)
        refractorySteps = numpy.stack(
            [
                numpy.where(
                    liquid.isExcitatory,
                    config.subStepsOf(parameters["refractoryMilliseconds"]["E"], subStepMilliseconds),
                    config.subStepsOf(parameters["refractoryMilliseconds"]["I"], subStepMilliseconds)
                ) for liquid in liquids
            ]
        )
        self.refractorySteps = utilities.asTensor(refractorySteps[:, None, :], device, torch.int64)
        self.excitatoryDelay = config.subStepsOf(parameters["delayMilliseconds"]["EE"], subStepMilliseconds)
        self.otherDelay = config.subStepsOf(parameters["delayMilliseconds"]["EI"], subStepMilliseconds)
        self.phases = -(-(max(self.excitatoryDelay, self.otherDelay) + 1) // self.subSteps)   # input steps the spike ring spans
        self.ringLength = self.phases * self.subSteps
        gains = numpy.broadcast_to(gains, (self.liquidCount,))
        inputSizes = numpy.broadcast_to(inputSizes, (self.liquidCount,))
        self.inputWeights = utilities.asTensor(
            numpy.stack([liquid.inputWeights * inputSize for liquid, inputSize in zip(liquids, inputSizes)]),
            device,
            dataType
        )
        # synapse slots: each liquid's E->E synapses (delay excitatoryDelay) in [0, E), the others (delay otherDelay)
        # in [E, S); unused slots have no weight and no target
        excitatorySlotCount = max(int((liquid.synapseTypes == 0).sum()) for liquid in liquids)
        slotCount = excitatorySlotCount + max(int((liquid.synapseTypes != 0).sum()) for liquid in liquids)
        self.excitatorySlotCount, self.slotCount = excitatorySlotCount, slotCount
        presynapticOfSlot = numpy.zeros((self.liquidCount, slotCount), numpy.int64)
        pushScales = numpy.zeros((self.liquidCount, slotCount))
        utilisations = numpy.zeros((self.liquidCount, slotCount))
        recoveryDecays = numpy.ones((self.liquidCount, slotCount))
        facilitationDecays = numpy.ones((self.liquidCount, slotCount))
        targetMatrix = numpy.zeros((self.liquidCount, slotCount, 2 * self.neuronCount))
        meanUtilisations = numpy.array([parameters["utilisation"][synapseType] for synapseType in config.SYNAPSE_TYPES])
        for i, (liquid, gain) in enumerate(zip(liquids, gains)):
            isExcitatoryToExcitatory = liquid.synapseTypes == 0
            slots = numpy.concatenate(
                [
                    numpy.arange(isExcitatoryToExcitatory.sum()),
                    excitatorySlotCount + numpy.arange((~isExcitatoryToExcitatory).sum())
                ]
            )
            order = numpy.concatenate(
                [numpy.flatnonzero(isExcitatoryToExcitatory), numpy.flatnonzero(~isExcitatoryToExcitatory)]
            )
            presynapticOfSlot[i, slots] = liquid.presynapticNeurons[order]
            pushScales[i, slots] = liquid.weights[order] * gain / meanUtilisations[liquid.synapseTypes[order]]
            utilisations[i, slots], recoveryDecays[i, slots], facilitationDecays[i, slots] = (
                liquid.utilisations[order],
                numpy.exp(-subStepMilliseconds / liquid.depressionMilliseconds[order]),
                numpy.exp(-subStepMilliseconds / liquid.facilitationMilliseconds[order])
            )
            targetMatrix[
                i,
                slots,
                liquid.postsynapticNeurons[order] + numpy.where(liquid.synapseTypes[order] < 2, 0, self.neuronCount)
            ] = 1.0   # E- / I-presynaptic currents
        self.presynapticOfSlot = utilities.asTensor(presynapticOfSlot, device, torch.int64)
        self.pushScales = utilities.asTensor(pushScales[:, None, :], device, dataType)
        self.utilisations = utilities.asTensor(utilisations[:, None, :], device, dataType)
        self.recoveryDecays = utilities.asTensor(recoveryDecays[:, None, :], device, dataType)
        self.facilitationDecays = utilities.asTensor(facilitationDecays[:, None, :], device, dataType)
        self.targetMatrix = utilities.asTensor(targetMatrix, device, dataType)

    def initialState(self, rowCount, startVoltages = None, filtered = False):
        liquidCount, neuronCount, slotCount = self.liquidCount, self.neuronCount, self.slotCount
        zeros = lambda *shape: torch.zeros(*shape, device = self.device, dtype = self.dataType)
        state = {
            "voltage": torch.full(
                (liquidCount, rowCount, neuronCount),
                config.REST_LEVEL,
                device = self.device,
                dtype = self.dataType
            ) if startVoltages is None
            else utilities.asTensor(startVoltages, self.device, self.dataType).expand(
                liquidCount,
                rowCount,
                neuronCount
            ).clone(),
            "refractory": torch.zeros(liquidCount, rowCount, neuronCount, device = self.device, dtype = torch.int64),
            "spikeHistory": zeros(self.ringLength, liquidCount, rowCount, neuronCount),
            "excitatoryCurrent": zeros(liquidCount, rowCount, neuronCount),
            "inhibitoryCurrent": zeros(liquidCount, rowCount, neuronCount),
            "inputCurrent": zeros(liquidCount, rowCount, neuronCount),
            "resources": torch.ones(liquidCount, rowCount, slotCount, device = self.device, dtype = self.dataType),
            "facilitation": zeros(liquidCount, rowCount, slotCount),
            "excitatorySources": self.presynapticOfSlot[:, None, :self.excitatorySlotCount].expand(
                liquidCount,
                rowCount,
                self.excitatorySlotCount
            ).contiguous(),
            "otherSources": self.presynapticOfSlot[:, None, self.excitatorySlotCount:].expand(
                liquidCount,
                rowCount,
                slotCount - self.excitatorySlotCount
            ).contiguous()
        }
        if filtered:
            state["filteredSpikes"] = zeros(liquidCount, rowCount, neuronCount)
        return state

    def step(self, state, inputSpikes, phase = 0, forcedSpikes = None, trace = None):
        """One input step (subSteps sub-steps) of the rows in state. Contract: state comes from initialState, and
        phase is the number of input steps it has already taken, modulo self.phases (the spike ring's position: a
        CUDA graph is captured per phase, so the phase cannot live in the state). StepRunner keeps that count."""
        voltage, refractory, spikeHistory, excitatoryCurrent, inhibitoryCurrent, inputCurrent, resources, facilitation = (
            state[key] for key in (
                "voltage",
                "refractory",
                "spikeHistory",
                "excitatoryCurrent",
                "inhibitoryCurrent",
                "inputCurrent",
                "resources",
                "facilitation"
            )
        )
        inputPush = torch.matmul(inputSpikes, self.inputWeights)
        spikeCounts = torch.zeros_like(voltage)
        zeros = torch.zeros_like(voltage)
        for i in range(self.subSteps):
            ringPosition = phase * self.subSteps + i
            isRefractory = refractory > 0
            if self.slotCount:
                resources = 1.0 - (1.0 - resources) * self.recoveryDecays
                facilitation = facilitation * self.facilitationDecays
                arrivals = torch.cat(
                    [
                        torch.gather(
                            spikeHistory[(ringPosition - self.excitatoryDelay) % self.ringLength],
                            2,
                            state["excitatorySources"]
                        ),
                        torch.gather(
                            spikeHistory[(ringPosition - self.otherDelay) % self.ringLength],
                            2,
                            state["otherSources"]
                        )
                    ],
                    2
                )
                facilitation = facilitation + arrivals * self.utilisations * (1.0 - facilitation)
                pushes = arrivals * self.pushScales * facilitation * resources
                resources = resources - arrivals * facilitation * resources
                postsynapticPushes = torch.bmm(pushes, self.targetMatrix)
                excitatoryPushes = postsynapticPushes[..., :self.neuronCount]
                inhibitoryPushes = postsynapticPushes[..., self.neuronCount:]
            else:
                excitatoryPushes = inhibitoryPushes = zeros
            excitatoryCurrent = self.excitatoryDecay * excitatoryCurrent + (1.0 - self.excitatoryDecay) * excitatoryPushes
            inhibitoryCurrent = self.inhibitoryDecay * inhibitoryCurrent + (1.0 - self.inhibitoryDecay) * inhibitoryPushes
            inputCurrent = self.inputDecay * inputCurrent + (1.0 - self.inputDecay) * (inputPush if i == 0 else zeros)
            newVoltage = (
                self.membraneDecay * voltage + (excitatoryCurrent + inhibitoryCurrent + inputCurrent)
                + self.backgroundInput
            )
            newVoltage = torch.where(isRefractory, voltage, newVoltage)
            spikes = (newVoltage >= 1.0) & ~isRefractory
            if forcedSpikes is not None:
                state["forcedFlips"] = state.get("forcedFlips", 0) + int((spikes != forcedSpikes[i]).sum())
                spikes = forcedSpikes[i].bool()
            voltage = torch.where(spikes, torch.full_like(newVoltage, config.RESET_LEVEL), newVoltage)
            refractory = torch.where(spikes, self.refractorySteps - 1, torch.clamp(refractory - 1, min = 0))
            spikeValues = spikes.to(self.dataType)
            spikeHistory[ringPosition % self.ringLength] = spikeValues
            spikeCounts = spikeCounts + spikeValues
            if "filteredSpikes" in state:
                state["filteredSpikes"].copy_(state["filteredSpikes"] * self.stateFilterDecay + spikeValues)
            if trace is not None:
                trace.append(
                    {
                        "voltage": voltage.clone(),
                        "excitatoryCurrent": excitatoryCurrent.clone(),
                        "inhibitoryCurrent": inhibitoryCurrent.clone(),
                        "inputCurrent": inputCurrent.clone(),
                        "resources": resources.clone(),
                        "facilitation": facilitation.clone(),
                        "spikes": spikes.clone()
                    }
                )
        for key, value in (
            ("voltage", voltage),
            ("refractory", refractory),
            ("excitatoryCurrent", excitatoryCurrent),
            ("inhibitoryCurrent", inhibitoryCurrent),
            ("inputCurrent", inputCurrent),
            ("resources", resources),
            ("facilitation", facilitation)
        ):
            state[key].copy_(value)
        return spikeCounts
