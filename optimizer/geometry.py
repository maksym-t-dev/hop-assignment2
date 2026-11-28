from common.config import EDGE_ISOLATION_MARGIN, MAX_TRAY_WEIGHT, TRAY_WIDTH, TRAY_LENGTH

def find_fitting_orientation(detail, free_width, free_length):
    padding = EDGE_ISOLATION_MARGIN
    start_width = float(detail["width"])
    start_length = float(detail["length"])
    start_height = float(detail["height"])
    sizes = [
        (start_width, start_length),
        (start_width, start_height),
        (start_length, start_height),
    ]
    variants = []
    for n in sizes:
        required_width = n[0] + 2*padding
        required_length = n[1] + 2*padding

        if required_width <= free_width and required_length <= free_length:
            variants.append([n[0], n[1]])
        if required_length <= free_width and required_width <= free_length:
            variants.append([n[1], n[0]])
    if not variants:
        return None
    return min(variants, key=lambda sides: sides[0] * sides[1])

def fits_weight(detail, cur_weight, max_weight=MAX_TRAY_WEIGHT):
    weight = float(detail["weight"])
    return cur_weight + weight <= max_weight

def fits_dimension(detail):
    det_fit = find_fitting_orientation(detail, TRAY_WIDTH, TRAY_LENGTH)
    return det_fit is not None

def split_free_place(free_place, placed_width, placed_length):
    taken_width = placed_width + 2 * EDGE_ISOLATION_MARGIN
    taken_length = placed_length + 2 * EDGE_ISOLATION_MARGIN

    remaining = []

    if free_place["width"] > taken_width:
        remaining.append({
            "x": free_place["x"] + taken_width,
            "y": free_place["y"],
            "width": free_place["width"] - taken_width,
            "length": taken_length,
        })
    if free_place["length"] > taken_length:
        remaining.append({
            "x": free_place["x"],
            "y": free_place["y"] + taken_length,
            "width": free_place["width"],
            "length": free_place["length"] - taken_length,
        })
    return remaining
