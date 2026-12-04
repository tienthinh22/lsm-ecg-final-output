"""The streaming multi-threshold encoder (3.5)."""
import numpy
import torch

from lsm_ecg.config import config


class StreamEncoder:
    """Multi-threshold spikes of streams, input steps [first, end): stream i is record recordIndices[i] from sample
    offsets[i] on. A level spikes at a sample whose level test differs from the previous sample's; nothing at a
    record's first sample, nothing after its last (the last sample is repeated, so nothing changes)."""
    def __init__(self, signals, recordIndices, offsets, device, levels = config.MULTITHRESHOLD_LEVELS):
        lengths = numpy.array([len(signal) for signal in signals], numpy.int64)
        starts = numpy.concatenate([[0], numpy.cumsum(lengths)[:-1]])
        self.concatenatedSignals = torch.from_numpy(numpy.concatenate(signals).astype(numpy.float32)).to(device)
        self.recordStarts = torch.as_tensor(starts[numpy.asarray(recordIndices)], device = device)
        self.lastSamples = torch.as_tensor(lengths[numpy.asarray(recordIndices)] - 1, device = device)
        self.offsets = torch.as_tensor(numpy.asarray(offsets, numpy.int64), device = device)
        self.thresholds = torch.from_numpy(numpy.linspace(0.0, 1.0, levels, dtype = numpy.float32)).to(device)
        self.device = device

    def __call__(self, first, end):
        steps = torch.arange(first - 1, end, device = self.device)
        samples = torch.minimum((self.offsets[:, None] + steps[None, :]).clamp(min = 0), self.lastSamples[:, None])
        above = self.concatenatedSignals[self.recordStarts[:, None] + samples][:, :, None] >= self.thresholds
        return (above[:, 1:] != above[:, :-1]).to(torch.uint8)     # (sample -1 is clamped to sample 0: no spike)
