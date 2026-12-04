"""Stepping a simulator through input steps (3.9): on a GPU each input step is recorded once as a CUDA graph and
replayed, so the many small operations of a step cost no Python or launch time."""
import torch


class StepRunner:
    """Steps rows (beats or streams) of a simulator through input steps. On a CUDA device each phase of an input
    step is captured once as a CUDA graph and replayed (graphs=False: plain PyTorch, the reference).

    It owns the rows' state and counts the input steps itself, so it hands the simulator the right phase. Contract:
    every step gets (rowCount, channels) input spikes or None; the output of a step is overwritten by the next one."""

    def __init__(self, simulator, rowCount, inputChannels, startVoltages = None, graphs = None, filtered = False):
        self.simulator, self.rowCount, self.stepIndex = simulator, rowCount, 0
        keywordArguments = {"filtered": True} if filtered else {}
        self.state = simulator.initialState(rowCount, startVoltages, **keywordArguments)
        self.startVoltages = startVoltages
        self.inputBuffer = torch.zeros(rowCount, inputChannels, device = simulator.device, dtype = simulator.dataType)
        self.outputBuffer = torch.zeros(
            simulator.liquidCount,
            rowCount,
            simulator.neuronCount,
            device = simulator.device,
            dtype = simulator.dataType
        )
        self.graphs = None
        if (simulator.device.type == "cuda") if graphs is None else graphs:
            self.captureGraphs()

    def eagerStep(self, phase):
        self.outputBuffer.copy_(self.simulator.step(self.state, self.inputBuffer, phase))

    def captureGraphs(self):
        backupOfKey = {key: value.clone() for key, value in self.state.items() if torch.is_tensor(value)}
        sideStream = torch.cuda.Stream(self.simulator.device)
        sideStream.wait_stream(torch.cuda.current_stream(self.simulator.device))
        with torch.cuda.stream(sideStream):
            for phase in range(self.simulator.phases):
                self.eagerStep(phase)                       # warm-up (cuBLAS handles, allocator)
        torch.cuda.current_stream(self.simulator.device).wait_stream(sideStream)
        self.graphs, memoryPool = [], None
        for phase in range(self.simulator.phases):
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph, pool = memoryPool):
                self.eagerStep(phase)
            memoryPool = graph.pool()
            self.graphs.append(graph)
        for key, value in backupOfKey.items():              # undo the warm-up
            self.state[key].copy_(value)

    def reset(self):
        """Back to the starting state (same rows), for the next batch."""
        freshState = self.simulator.initialState(
            self.rowCount,
            self.startVoltages,
            **({"filtered": True} if "filteredSpikes" in self.state else {})
        )
        for key, value in freshState.items():
            self.state[key].copy_(value)
        self.stepIndex = 0

    def step(self, inputSpikes):
        """inputSpikes: (B, channels) input spikes of this input step (None: silent). Returns the step's spike counts
        (L, B, N), valid until the next call."""
        if inputSpikes is None:
            self.inputBuffer.zero_()
        else:
            self.inputBuffer.copy_(inputSpikes)
        phase = self.stepIndex % self.simulator.phases
        if self.graphs is not None:
            self.graphs[phase].replay()
        else:
            self.eagerStep(phase)
        self.stepIndex += 1
        return self.outputBuffer
