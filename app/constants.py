"""Application constants and default values."""

from dataclasses import dataclass
from typing import Final

# Application metadata
APP_NAME: Final[str] = "DucksCrosshair"
APP_VERSION: Final[str] = "1.2.0"
ORG_NAME: Final[str] = "DucksCrosshair"

# Settings file
SETTINGS_DIR_NAME: Final[str] = "DucksCrosshair"
SETTINGS_FILE_NAME: Final[str] = "settings.json"
SETTINGS_SCHEMA_VERSION: Final[int] = 1

# Default crosshair settings
@dataclass(frozen=True)
class DefaultCrosshair:
    gap: int = 2
    length: int = 6
    thickness: int = 2
    size: int = 6
    color: str = "#00FF00"
    opacity: float = 1.0
    scale: float = 1.0


# Validation ranges
VALIDATION_RANGES: Final[dict] = {
    "gap": (0, 50),
    "length": (0, 100),
    "thickness": (1, 20),
    "size": (0, 50),
    "opacity": (0.0, 1.0),
    "outline_thickness": (0, 10),
    "dynamic_spread_limit": (0.0, 1.0),
    "split_distance": (0, 100),
    "inner_split_alpha": (0, 255),
    "outer_split_alpha": (0, 255),
    "split_size_ratio": (0.0, 1.0),
    "reference_resolution": (640, 7680),
    "scope_dot_scale": (0.0, 10.0),
    "style": (0, 9),
}

# CS2 Share code alphabet (base32 variant)
CS2_ALPHABET: Final[str] = "ABCDEFGHJKLMNOPQRSTUVWXYZ234567"
CS2_ALPHABET_MAP: Final[dict] = {c: i for i, c in enumerate(CS2_ALPHABET)}

# Preview backgrounds
PREVIEW_BACKGROUNDS: Final[list] = ["light", "dark", "checkerboard"]

# Monitor refresh interval (ms)
MONITOR_REFRESH_INTERVAL: Final[int] = 2000

# Settings debounce (ms)
SETTINGS_DEBOUNCE_MS: Final[int] = 500