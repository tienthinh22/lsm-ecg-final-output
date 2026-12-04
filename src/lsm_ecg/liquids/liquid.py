"""A realised liquid (3.4, Table 3.5)."""
import dataclasses

import numpy


@dataclasses.dataclass
class Liquid:
    """The realised network: neuron types and positions, input weights at their size, and the recurrent synapses.
    Time constants are kept in ms; the simulator turns them into factors for its time grid."""
    kind: str                         # "paper" or "maass"
    isExcitatory: numpy.ndarray       # (N,) bool
    positions: numpy.ndarray          # (N, 3) grid positions
    inputWeights: numpy.ndarray       # (channels, N) input weights at their size, >= 0
    presynapticNeurons: numpy.ndarray   # (S,) recurrent synapses, sorted by type (EE, EI, IE, II), then pre, then post
    postsynapticNeurons: numpy.ndarray
    synapseTypes: numpy.ndarray       # (S,) 0..3
    weights: numpy.ndarray            # (S,) signed weight: the push of one spike, in thresholds (Maass: at g = 1, U = U-bar)
    utilisations: numpy.ndarray = None            # (S,) dynamic synapses (Maass only)
    depressionMilliseconds: numpy.ndarray = None
    facilitationMilliseconds: numpy.ndarray = None
    metadata: dict = dataclasses.field(default_factory = dict)

    @property
    def neuronCount(self):
        return len(self.isExcitatory)

    @property
    def synapseCount(self):
        return len(self.presynapticNeurons)

    @property
    def inputNeuronMask(self):
        return (self.inputWeights != 0).any(0)
