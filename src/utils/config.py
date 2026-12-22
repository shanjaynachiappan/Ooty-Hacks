"""Central configuration for Biodiversity Discovery AI (Phase 1).

Every path is derived from one project root, so notebooks and scripts behave
the same for every teammate.
"""
from __future__ import annotations

import os
import random
from dataclasses import dataclass
from pathlib import Path

PROJECT_NAME = "Biodiversity_Discovery_AI"
DEFAULT_PROJECT_ROOT = Path("/content/drive/MyDrive") / PROJECT_NAME

# Reproducibility
SEED = 42

# Supported formats (lower-case extensions)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3", ".ogg", ".m4a"}

# Phase 1 planning targets: NOT confirmed dataset counts
TARGET_KNOWN_SPECIES = 20
TARGET_UNKNOWN_SPECIES = 6
TARGET_CLIPS_PER_SPECIES = 60
TARGET_IMAGES_PER_SPECIES = 60

# Plausibility bounds for metadata checks (metres)
ELEVATION_MIN_M = -500
ELEVATION_MAX_M = 9000


@dataclass(frozen=True)
class ProjectPaths:
    root: Path

    @property
    def datasets(self) -> Path: return self.root / "Datasets"
    @property
    def raw(self) -> Path: return self.datasets / "Raw"
    @property
    def raw_audio(self) -> Path: return self.raw / "Audio"
    @property
    def raw_images(self) -> Path: return self.raw / "Images"
    @property
    def raw_noise(self) -> Path: return self.raw / "Noise"
    @property
    def processed(self) -> Path: return self.datasets / "Processed"
    @property
    def metadata(self) -> Path: return self.datasets / "Metadata"
    @property
    def splits(self) -> Path: return self.metadata / "splits"
    @property
    def observations_csv(self) -> Path: return self.metadata / "observations.csv"
    @property
    def species_profiles_csv(self) -> Path: return self.metadata / "species_profiles.csv"
    @property
    def notebooks(self) -> Path: return self.root / "Notebooks"
    @property
    def models(self) -> Path: return self.root / "Models"
    @property
    def reports(self) -> Path: return self.root / "Reports"


def get_paths(root: str | Path | None = None) -> ProjectPaths:
    """Project paths. Priority: argument > $BDA_PROJECT_ROOT > Google Drive default."""
    if root is None:
        root = os.environ.get("BDA_PROJECT_ROOT", DEFAULT_PROJECT_ROOT)
    return ProjectPaths(Path(root))


def set_seed(seed: int = SEED) -> int:
    """Seed Python, NumPy and (if installed) PyTorch."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch
        torch.manual_seed(seed)
    except ImportError:
        pass
    return seed
