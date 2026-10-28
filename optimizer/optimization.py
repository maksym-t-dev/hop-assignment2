from __future__ import annotations

from datetime import datetime
from .geometry import find_fitting_orientation
from .geometry import fits_weight
from .geometry import split_free_place
from .geometry import fits_dimension


def make_tray(number):
    free_places = [{
        "x": 0,
        "y": 0,
        "width": 500,
        "length": 500,
    }]
    placements = []
    tray = {
        "number": number,
        "dimensions": [500, 500],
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
    x = refresh[0]["x"] + 5
    y = refresh[0]["y"] + 5    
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
    order_time = detail.get("order_time")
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


def place_trays(details):
    trays = []
    if not details:
        return trays

    valid_details = [
        d for d in details
        if fits_dimension(d) and fits_weight(d, 0)
    ]
    if not valid_details:
        return trays

    shift_groups = {}
    for d in valid_details:
        s = _extract_shift(d)
        if s not in shift_groups:
            shift_groups[s] = []
        shift_groups[s].append(d)

    distinct_shifts = {s for s in shift_groups if s is not None}
    if len(distinct_shifts) > 1:
        sorted_keys = sorted(
            shift_groups.keys(),
            key=lambda k: ("" if k is None else str(k))
        )
        n = 1
        for s in sorted_keys:
            remaining = list(shift_groups[s])
            while remaining:
                tray = make_tray(n)
                remaining = locate_in_tray(remaining, tray)
                if not tray["placements"] and remaining:
                    return None
                trays.append(tray)
                n += 1
        return trays
    else:
        n = 1
        remaining = list(valid_details)
        while remaining:
            tray = make_tray(n)
            remaining = locate_in_tray(remaining, tray)
            if not tray["placements"] and remaining:
                return None
            trays.append(tray)
            n += 1
        return trays
