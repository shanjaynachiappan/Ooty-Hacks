"""Record the runtime environment for reproducibility."""
from __future__ import annotations

import importlib
import platform
import subprocess
import sys
from datetime import datetime

DEFAULT_PACKAGES = ["numpy", "pandas", "PIL", "soundfile", "librosa", "sklearn",
                    "requests", "matplotlib", "torch", "tensorflow"]


def get_environment_info(packages=DEFAULT_PACKAGES) -> dict:
    info = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": {},
    }
    for name in packages:
        try:
            info["packages"][name] = getattr(importlib.import_module(name), "__version__", "unknown")
        except Exception:
            info["packages"][name] = None
    try:
        out = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=10).stdout.strip()
        info["gpu"] = out or None
    except Exception:
        info["gpu"] = None
    return info
