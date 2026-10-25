"""Общий пакет констант и контрактов данных (Data Contract) для всех участников."""

from common.config import (
    DEFAULT_ISOLATION_GAP,
    FLOAT_TOLERANCE,
    MAX_TRAY_WEIGHT,
    TRAY_AREA,
    TRAY_LENGTH,
    TRAY_WIDTH,
)
from common.models import (
    Face,
    Part,
    Placement,
    PlacementResult,
    Rotation,
    Tray,
    ValidationError,
    ValidationReport,
)

__all__ = [
    "DEFAULT_ISOLATION_GAP",
    "FLOAT_TOLERANCE",
    "MAX_TRAY_WEIGHT",
    "TRAY_AREA",
    "TRAY_LENGTH",
    "TRAY_WIDTH",
    "Face",
    "Part",
    "Placement",
    "PlacementResult",
    "Rotation",
    "Tray",
    "ValidationError",
    "ValidationReport",
]
