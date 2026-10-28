"""Grouping by shifts, filtering invalid parts, and sorting."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Callable

from common.config import (
    INSULATION_CM,
    TRAY_MAX_WEIGHT_KG,
    USABLE_LENGTH_CM,
    USABLE_WIDTH_CM,
)


def shift_group(dt: datetime) -> str:
    """Assign midday (12:00:00) to PM; everything before is AM."""
    period = "AM" if dt.hour < 12 else "PM"
    return f"{dt.date().isoformat()}_{period}"


def _fits_in_tray(d: dict) -> bool:
    """Checks whether part fits in 500x500 with 5 cm insulation on each side in at least one orientation."""
    a, b, c = d["length"], d["width"], d["height"]
    for fp in ((a, b), (a, c), (b, c)):
        if ((fp[0] <= USABLE_WIDTH_CM and fp[1] <= USABLE_LENGTH_CM)
                or (fp[1] <= USABLE_WIDTH_CM and fp[0] <= USABLE_LENGTH_CM)):
            return True
    return False


def split_possible(details: list[dict]) -> tuple[list[dict], list[dict]]:
    ok, bad = [], []
    for d in details:
        if d["weight"] > TRAY_MAX_WEIGHT_KG or not _fits_in_tray(d):
            bad.append(d)
        else:
            ok.append(d)
    return ok, bad


def _max_face_area(d):
    a, b, c = d["length"], d["width"], d["height"]
    return max(a * b, a * c, b * c)


def _volume(d):
    return d["length"] * d["width"] * d["height"]


def _max_dim(d):
    return max(d["length"], d["width"], d["height"])


SORT_STRATEGIES: dict[str, Callable[[list[dict]], list[dict]]] = {
    "area_desc": lambda ds: sorted(ds, key=_max_face_area, reverse=True),
    "volume_desc": lambda ds: sorted(ds, key=_volume, reverse=True),
    "max_dim_desc": lambda ds: sorted(ds, key=_max_dim, reverse=True),
    "weight_desc": lambda ds: sorted(ds, key=lambda d: d["weight"], reverse=True),
    "order_time": lambda ds: sorted(ds, key=lambda d: (d["order_time"], d["part_name"], d["order_id"])),
}


def prepare(details: list[dict], strategy: str = "area_desc") -> dict[str, list[dict]]:
    """
    Returns {group_key: [detail, ...]} sorted by strategy.

    - groups by shifts (YYYY-MM-DD_AM / _PM);
    - filters impossible details (marks group="unplaced:*");
    - sorts each group.
    """
    if strategy not in SORT_STRATEGIES:
        raise ValueError(f"unknown strategy {strategy!r}")

    ok, bad = split_possible(details)
    grouped: dict[str, list[dict]] = defaultdict(list)
    for d in bad:
        d["group"] = (
            "unplaced:overweight"
            if d["weight"] > TRAY_MAX_WEIGHT_KG
            else "unplaced:too_big"
        )
        grouped[d["group"]].append(d)

    for d in ok:
        d["group"] = shift_group(d["order_time"])
        grouped[d["group"]].append(d)

    sorter = SORT_STRATEGIES[strategy]
    return {k: sorter(v) for k, v in sorted(grouped.items())}
