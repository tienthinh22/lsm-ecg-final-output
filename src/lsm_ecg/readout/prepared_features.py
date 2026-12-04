"""A training matrix scaled once for the readout of [1] (Table 3.6)."""
import numpy
from sklearn.preprocessing import StandardScaler

from lsm_ecg.config import config
from lsm_ecg.readout import readout


class PreparedFeatures:
    """A training matrix scaled once: the scaler fitted on the training rows only (batched partial_fit, as the
    authors fit it), the scaled rows kept for every readout fitted on them."""
    def __init__(self, counts, rows):
        batchSize = config.READOUT["batchSize"]
        self.scaler = StandardScaler()
        for start in range(0, len(rows), batchSize):
            self.scaler.partial_fit(readout.rates(counts, rows[start:start + batchSize]))
        self.features = numpy.concatenate(
            [self.transform(counts, rows[start:start + batchSize]) for start in range(0, len(rows), batchSize)]
        )

    def transform(self, counts, rows):
        return self.scaler.transform(readout.rates(counts, rows)).astype(numpy.float32)
