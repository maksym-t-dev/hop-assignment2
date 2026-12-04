"""Configuration constants for furnace tray packing optimization."""

# Canonical physical tray and insulation parameters (in cm and kg)
TRAY_WIDTH: float = 500.0
TRAY_LENGTH: float = 500.0
TRAY_AREA: float = TRAY_WIDTH * TRAY_LENGTH

MAX_TRAY_WEIGHT: float = 200.0

EDGE_ISOLATION_MARGIN: float = 5.0
PART_ISOLATION_GAP: float = 2 * EDGE_ISOLATION_MARGIN
DEFAULT_ISOLATION_GAP: float = PART_ISOLATION_GAP

USABLE_TRAY_WIDTH: float = TRAY_WIDTH - 2 * EDGE_ISOLATION_MARGIN
USABLE_TRAY_LENGTH: float = TRAY_LENGTH - 2 * EDGE_ISOLATION_MARGIN

# Numerical tolerance for floating-point accumulation comparisons
FLOAT_TOLERANCE: float = 1e-6

# Backwards-compatible unit-suffixed aliases used across modules
TRAY_WIDTH_CM: float = TRAY_WIDTH
TRAY_LENGTH_CM: float = TRAY_LENGTH
TRAY_MAX_WEIGHT_KG: float = MAX_TRAY_WEIGHT
INSULATION_CM: float = EDGE_ISOLATION_MARGIN
GAP_BETWEEN_CM: float = PART_ISOLATION_GAP
USABLE_WIDTH_CM: float = USABLE_TRAY_WIDTH
USABLE_LENGTH_CM: float = USABLE_TRAY_LENGTH
