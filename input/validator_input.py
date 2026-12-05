"""Grouping by shifts, filtering invalid parts, and sorting."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import math
from typing import Callable

from common.config import (
    MAX_TRAY_WEIGHT,
    USABLE_TRAY_LENGTH,
    USABLE_TRAY_WIDTH,
)
from .input_loader import _parse_datetime


def _coerce_datetime(value: datetime | str) -> datetime:
    """Ensure timestamp is a naive local datetime."""
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            raise ValueError(f"Timezone-aware datetime is not supported: {value!r}")
        return value
    if isinstance(value, str):
        return _parse_datetime(value, 0)
    raise TypeError(f"Expected datetime or timestamp string, got {type(value).__name__}")


def shift_group(dt: datetime | str) -> str:
    """Assign midday (12:00:00) to PM; everything before is AM."""
    parsed = _coerce_datetime(dt)
    period = "AM" if parsed.hour < 12 else "PM"
    return f"{parsed.date().isoformat()}_{period}"


def _validate_numeric_fields(d: dict) -> tuple[float, float, float, float]:
    """Validate that part dimensions and weight are finite positive numbers."""
    length = float(d["length"])
    width = float(d["width"])
    height = float(d["height"])
    weight = float(d["weight"])
    if not all(math.isfinite(v) and v > 0 for v in (length, width, height, weight)):
        raise ValueError(
            f"Part dimensions and weight must be finite and positive: {d.get('order_id')!r}"
        )
    return length, width, height, weight


def _fits_in_tray(d: dict) -> bool:
    """Check whether part fits in 500x500 with 5 cm edge insulation in at least one 3D orientation."""
    a, b, c, _ = _validate_numeric_fields(d)
    for fp in ((a, b), (a, c), (b, c)):
        if (
            (fp[0] <= USABLE_TRAY_WIDTH and fp[1] <= USABLE_TRAY_LENGTH)
            or (fp[1] <= USABLE_TRAY_WIDTH and fp[0] <= USABLE_TRAY_LENGTH)
        ):
            return True
    return False


def split_possible(details: list[dict]) -> tuple[list[dict], list[dict]]:
    """Partition details into feasible (`ok`) and infeasible (`bad`) items.

    Single-item feasibility uses exact physical limits (weight <= 200 kg and
    base footprint <= 490x490 cm) to stay strictly consistent with the
    specification and downstream optimizer feasibility checks.
    """
    ok: list[dict] = []
    bad: list[dict] = []
    for d in details:
        _, _, _, weight = _validate_numeric_fields(d)
        if weight > MAX_TRAY_WEIGHT or not _fits_in_tray(d):
            bad.append(d)
        else:
            ok.append(d)
    return ok, bad


def _max_face_area(d: dict) -> float:
    a, b, c = float(d["length"]), float(d["width"]), float(d["height"])
    return max(a * b, a * c, b * c)


def _min_face_area(d: dict) -> float:
    a, b, c = float(d["length"]), float(d["width"]), float(d["height"])
    return min(a * b, a * c, b * c)


def _volume(d: dict) -> float:
    return float(d["length"]) * float(d["width"]) * float(d["height"])


def _max_dim(d: dict) -> float:
    return max(float(d["length"]), float(d["width"]), float(d["height"]))


SORT_STRATEGIES: dict[str, Callable[[list[dict]], list[dict]]] = {
    "area_desc": lambda ds: sorted(ds, key=_max_face_area, reverse=True),
    "min_area_desc": lambda ds: sorted(ds, key=_min_face_area, reverse=True),
    "volume_desc": lambda ds: sorted(ds, key=_volume, reverse=True),
    "max_dim_desc": lambda ds: sorted(ds, key=_max_dim, reverse=True),
    "weight_desc": lambda ds: sorted(ds, key=lambda d: float(d["weight"]), reverse=True),
    # Python's Timsort is stable: preserves original CSV order for equal timestamps.
    "order_time": lambda ds: sorted(ds, key=lambda d: _coerce_datetime(d["order_time"])),
}


def prepare(details: list[dict], strategy: str = "area_desc") -> dict[str, list[dict]]:
    """
    Return `{group_key: [detail, ...]}` sorted by `strategy` without mutating caller dicts.

    - groups feasible parts by half-day shifts (`YYYY-MM-DD_AM` / `YYYY-MM-DD_PM`);
    - separates infeasible parts into `unplaced:overweight` and `unplaced:too_big`;
    - sorts each group deterministically using `strategy`.
    """
    if strategy not in SORT_STRATEGIES:
        raise ValueError(f"unknown strategy {strategy!r}")

    ok, bad = split_possible(details)
    grouped: dict[str, list[dict]] = defaultdict(list)
    for d in bad:
        reason = (
            "unplaced:overweight"
            if float(d["weight"]) > MAX_TRAY_WEIGHT
            else "unplaced:too_big"
        )
        grouped[reason].append({**d, "group": reason})

    for d in ok:
        group_name = shift_group(d["order_time"])
        grouped[group_name].append({**d, "group": group_name})

    sorter = SORT_STRATEGIES[strategy]
    return {k: sorter(v) for k, v in sorted(grouped.items())}
