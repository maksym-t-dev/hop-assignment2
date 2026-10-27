"""Grupovanie podľa zmien, filtrovanie nemožných dielov a radenie."""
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
    """Полудень (12:00:00) відносимо до PM; усе до нього — AM."""
    period = "AM" if dt.hour < 12 else "PM"
    return f"{dt.date().isoformat()}_{period}"


def _fits_in_tray(d: dict) -> bool:
    """Чи влазить деталь у 500×500 з ізоляцією 5 см з кожного боку,
    хоч в одній з 6 орієнтацій (грань + поворот 90°)."""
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


def _max_face_area(d): a,b,c = d["length"],d["width"],d["height"]; return max(a*b,a*c,b*c)
def _volume(d):        return d["length"]*d["width"]*d["height"]
def _max_dim(d):       return max(d["length"], d["width"], d["height"])


SORT_STRATEGIES: dict[str, Callable[[list[dict]], list[dict]]] = {
    "area_desc":    lambda ds: sorted(ds, key=_max_face_area, reverse=True),
    "volume_desc":  lambda ds: sorted(ds, key=_volume,        reverse=True),
    "max_dim_desc": lambda ds: sorted(ds, key=_max_dim,       reverse=True),
    "weight_desc":  lambda ds: sorted(ds, key=lambda d: d["weight"], reverse=True),
    # для baseline (хронологічно, як робить фірма зараз)
    "order_time":   lambda ds: sorted(ds, key=lambda d: (d["order_time"], d["part_name"], d["order_id"])),
}


def prepare(details: list[dict], strategy: str = "area_desc") -> dict[str, list[dict]]:
    """
    Повертає {group_key: [detail, ...]}, відсортований за strategy.

    - групує за змінами (YYYY-MM-DD_AM / _PM);
    - відсіює неможливі деталі (маркує group="unplaced:*");
    - сортує кожну групу.
    """
    if strategy not in SORT_STRATEGIES:
        raise ValueError(f"unknown strategy {strategy!r}")

    ok, bad = split_possible(details)
    for d in bad:
        d["group"] = ("unplaced:overweight"
                      if d["weight"] > TRAY_MAX_WEIGHT_KG
                      else "unplaced:too_big")

    grouped: dict[str, list[dict]] = defaultdict(list)
    for d in ok:
        d["group"] = shift_group(d["order_time"])
        grouped[d["group"]].append(d)

    sorter = SORT_STRATEGIES[strategy]
    return {k: sorter(v) for k, v in sorted(grouped.items())}