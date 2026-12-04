"""Correction 1 (3.4): the Gamma distribution as [1] describes it."""
import torch


class GammaShapeScale(torch.distributions.Gamma):
    """[1] passes the mean mu as PyTorch's second argument, which is the rate. Read as a scale, as [1] intends:
    Gamma(shape k, scale mu / k), mean mu."""
    def __init__(self, concentration, scale, validate_args = None):
        super().__init__(concentration, 1.0 / torch.as_tensor(scale, dtype = torch.float32), validate_args)
