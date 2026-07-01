"""
Architected deep-learning downscaler for AMD Instinct GPU accelerators (ROCm / PyTorch).
Operational pipeline uses scipy bicubic; this module is the national-scale HPC path.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

try:
    import torch
    import torch.nn as nn

    _TORCH_AVAILABLE = True
except ImportError:  # pragma: no cover - optional architected dependency
    torch = None  # type: ignore[assignment]
    nn = None  # type: ignore[assignment]
    _TORCH_AVAILABLE = False


if _TORCH_AVAILABLE:

    class AMDClimateDownscalerNet(nn.Module):
        """
        Super-resolution ConvLSTM-style network for spatial weather tensor downscaling
        on AMD Instinct GPU accelerators via ROCm HIP runtimes.
        """

        def __init__(self, in_channels: int = 2, out_channels: int = 1, hidden_dim: int = 64):
            super().__init__()
            self.encoder = nn.Sequential(
                nn.Conv2d(in_channels, hidden_dim, kernel_size=3, padding=1),
                nn.ReLU(inplace=True),
                nn.Conv2d(hidden_dim, hidden_dim * 2, kernel_size=3, padding=1),
                nn.ReLU(inplace=True),
            )
            self.upsample = nn.Sequential(
                nn.Conv2d(hidden_dim * 2, hidden_dim * 4, kernel_size=3, padding=1),
                nn.PixelShuffle(upscale_factor=2),
                nn.ReLU(inplace=True),
                nn.Conv2d(hidden_dim, out_channels, kernel_size=3, padding=1),
            )

        def forward(self, x: "torch.Tensor") -> "torch.Tensor":
            features = self.encoder(x)
            return self.upsample(features)

else:

    class AMDClimateDownscalerNet:  # type: ignore[no-redef]
        """Placeholder when PyTorch is not installed."""

        def __init__(self, *args, **kwargs) -> None:
            raise ImportError(
                "PyTorch is required for AMDClimateDownscalerNet. "
                "Install with: pip install torch --index-url https://download.pytorch.org/whl/rocm6.0"
            )


def initialize_amd_hpc_session():
    """
    Initialize runtime bindings for AMD ROCm / CUDA-compatible PyTorch device mapping.
    Returns (model, device) or raises ImportError when torch is unavailable.
    """
    if not _TORCH_AVAILABLE:
        raise ImportError("PyTorch not installed — AMD HPC path is architected only.")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info("[HPC-LOG] Binding Climate Simulation Core to execution device: %s", device)
    if torch.cuda.is_available():
        logger.info("[HPC-LOG] Detected Hardware Device: %s", torch.cuda.get_device_name(0))

    model = AMDClimateDownscalerNet().to(device)
    model.eval()
    return model, device
