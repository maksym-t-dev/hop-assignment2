from geometry import find_fitting_orientation
from geometry import fits_weight
from geometry import split_free_place
from geometry import fits_dimension

def make_tray(number):
    free_places = [{
            "x": 0,
            "y": 0,
            "width": 500,
            "length": 500,
    }]
    placements = []
    tray = ({
        "number": number,
        "dimensions": [500, 500],
        "weight": 0,
        "free_places": free_places,
        "placements": placements,
    })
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
    y= refresh[0]["y"] + 5    
    weight = tray["weight"] + float(detail["weight"])
    cordintaion = ({
        "x": x,
        "y": y,
    })
    placement = ({
        "detail": detail,
        "tray_number": tray["number"],
        "cordination": cordintaion,
        "orientation": orientation,
        "weight": float(detail["weight"]), 
    })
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

def place_trays(details):
    trays = []
    if not details:
        return trays
    n = 1
    remaining = details

    for detail in details:
        if not fits_dimension(detail):
            raise ValueError(detail["order_id"], detail["part_name"], "detail not fits dimension")
        if not fits_weight(detail, 0):
            raise ValueError(detail["order_id"], detail["part_name"], "detail not fits weight")

    while remaining:        
        tray = make_tray(n)
        remaining = locate_in_tray(remaining, tray)
        if not tray["placements"] and remaining:
            return None
        trays.append(tray)
        n+=1
    return trays

