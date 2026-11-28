from __future__ import annotations

from datetime import datetime
from math import isfinite
from common.config import EDGE_ISOLATION_MARGIN, TRAY_WIDTH, TRAY_LENGTH
from .geometry import find_fitting_orientation
from .geometry import fits_weight
from .geometry import split_free_place
from .geometry import fits_dimension


def make_tray(number):
    free_places = [{
        "x": 0,
        "y": 0,
        "width": TRAY_WIDTH,
        "length": TRAY_LENGTH,
    }]
    placements = []
    tray = {
        "number": number,
        "dimensions": [TRAY_WIDTH, TRAY_LENGTH],
        "weight": 0,
        "free_places": free_places,
        "placements": placements,
    }
    return tray


def find_best_place(detail, free_places, cur_weight):
    best_place = None
    best_orientation = None
    best_area = float("inf")

    if not fits_weight(detail, cur_weight):
        return None

    for place in free_places:
        orientation = find_fitting_orientation(detail, place["width"], place["length"])
        if orientation is None:
            continue
        area = place["width"] * place["length"]

        if area < best_area:
            best_area = area
            best_place = place
            best_orientation = orientation
    if best_place is None:
        return None
    return best_place, best_orientation


def refresh_places(detail, free_places, cur_weight):
    b_place = find_best_place(detail, free_places, cur_weight)
    if b_place is None:
        return None
    free_places.remove(b_place[0])
    ls = split_free_place(b_place[0], b_place[1][0], b_place[1][1])
    free_places.extend(ls)
    return b_place


def locate_detail(detail, tray):
    refresh = refresh_places(detail, tray["free_places"], tray["weight"])
    if refresh is None:
        return None
    orientation = refresh[1]
    x = refresh[0]["x"] + EDGE_ISOLATION_MARGIN
    y = refresh[0]["y"] + EDGE_ISOLATION_MARGIN
    weight = tray["weight"] + float(detail["weight"])
    cordintaion = {
        "x": x,
        "y": y,
    }
    placement = {
        "detail": detail,
        "tray_number": tray["number"],
        "cordination": cordintaion,
        "orientation": orientation,
        "weight": float(detail["weight"]),
    }
    tray["placements"].append(placement)
    tray["weight"] = weight
    return placement


def locate_in_tray(details, tray):
    remaining = []
    for detail in details:
        loc = locate_detail(detail, tray)
        if loc is None:
            remaining.append(detail)
    return remaining


def _extract_shift(detail):
    group = detail.get("group")
    if group and not str(group).startswith("unplaced"):
        return str(group)
    order_time = detail.get("order_time", detail.get("ordered_at"))
    if isinstance(order_time, datetime):
        period = "AM" if order_time.hour < 12 else "PM"
        return f"{order_time.date().isoformat()}_{period}"
    if isinstance(order_time, str):
        try:
            dt = datetime.fromisoformat(order_time)
            period = "AM" if dt.hour < 12 else "PM"
            return f"{dt.date().isoformat()}_{period}"
        except ValueError:
            pass
    return None


def _pack_ordered(details):
    """Pack one time window without changing the supplied details."""
    trays = []
    remaining = list(details)
    while remaining:
        tray = make_tray(len(trays) + 1)
        remaining = locate_in_tray(remaining, tray)
        if not tray["placements"]:
            raise RuntimeError("No placement progress for individually feasible parts")
        trays.append(tray)
    return trays


def _chronological_key(detail):
    value = detail.get("order_time", detail.get("ordered_at"))
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value or "")


def _best_group_packing(details):
    """Try deterministic greedy orders; preserve the original order as a candidate."""
    def dimensions(detail):
        return sorted(float(detail[key]) for key in ("length", "width", "height"))

    orders = [
        list(details),
        sorted(details, key=lambda d: dimensions(d)[0] * dimensions(d)[1], reverse=True),
        sorted(details, key=lambda d: float(d["weight"]), reverse=True),
        sorted(details, key=lambda d: dimensions(d)[-1], reverse=True),
        sorted(details, key=_chronological_key),
    ]
    best = None
    for ordered in orders:
        candidate = _pack_ordered(ordered)
        # The input-order candidate wins ties; no larger footprints are rewarded.
        if best is None or len(candidate) < len(best):
            best = candidate
    return best


def place_trays(details):
    """Optimize each shift independently; impossible parts are reported by the adapter.

    The public list-of-trays format is preserved. Each shift starts numbering at 1.
    Multiple deterministic greedy runs improve tray count without claiming a
    globally optimal solution.
    """
    shift_groups = {}
    for detail in details:
        values = [float(detail[key]) for key in ("length", "width", "height", "weight")]
        if not all(isfinite(value) and value > 0 for value in values):
            raise ValueError("Part dimensions and weight must be finite and positive", detail.get("order_id"))
        if not fits_dimension(detail) or not fits_weight(detail, 0):
            continue
        shift = _extract_shift(detail)
        shift_groups.setdefault(shift, []).append(detail)

    trays = []
    for shift in sorted(shift_groups, key=lambda value: str(value or "")):
        trays.extend(_best_group_packing(shift_groups[shift]))
    return trays
