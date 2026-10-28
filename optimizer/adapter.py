from __future__ import annotations

from datetime import datetime
import time

from common.config import (
    FLOAT_TOLERANCE,
    MAX_TRAY_WEIGHT,
    TRAY_LENGTH,
    TRAY_WIDTH,
)
from common.models import Part, Placement, PlacementResult, Tray
from .optimization import place_trays


def detail_to_part(detail: dict) -> Part:
    """Converts a detail dictionary to a Part model instance."""
    order_id = str(
        detail.get("order_id")
        or detail.get("id")
        or f"PART-{id(detail)}"
    )
    part_name = str(
        detail.get("part_name")
        or detail.get("name")
        or "Unnamed"
    )
    length = float(detail["length"])
    width = float(detail["width"])
    height = float(detail["height"])
    weight = float(detail["weight"])

    order_date = "1970-01-01"
    half_day = 1

    order_time = detail.get("order_time")
    group = detail.get("group")

    if isinstance(order_time, datetime):
        order_date = order_time.strftime("%Y-%m-%d")
        half_day = 1 if order_time.hour < 12 else 2
    elif group and "_" in str(group) and not str(group).startswith("unplaced"):
        group_str = str(group)
        date_part, period_part = group_str.rsplit("_", 1)
        order_date = date_part
        half_day = 1 if "AM" in period_part.upper() else 2
    elif isinstance(order_time, str):
        try:
            dt = datetime.fromisoformat(order_time)
            order_date = dt.strftime("%Y-%m-%d")
            half_day = 1 if dt.hour < 12 else 2
        except ValueError:
            pass

    return Part(
        id=order_id,
        name=part_name,
        length=length,
        width=width,
        height=height,
        weight=weight,
        order_date=order_date,
        half_day=half_day,
    )


def convert_optimizer_trays_to_result(
    trays: list[dict],
    all_parts: list[Part],
    algorithm_name: str = "Participant 2 Optimizer (3D)",
    execution_time_sec: float = 0.0,
) -> PlacementResult:
    """Converts Participant 2 optimizer output trays into a PlacementResult model."""
    parts_by_id = {part.id: part for part in all_parts}
    result_trays: list[Tray] = []

    for tray in trays:
        tray_id = int(tray.get("number", 0))
        dimensions = tray.get("dimensions", [TRAY_WIDTH, TRAY_LENGTH])
        max_width = float(dimensions[0])
        max_length = float(dimensions[1])

        raw_placements = tray.get("placements", [])
        tray_placements: list[Placement] = []

        for p in raw_placements:
            detail = p.get("detail", {})
            part_id = str(detail.get("order_id", ""))
            part = parts_by_id.get(part_id)
            if part is None:
                part = detail_to_part(detail)

            cord = p.get("cordination") or p.get("coordinates") or {}
            x = float(cord.get("x", 0.0))
            y = float(cord.get("y", 0.0))

            orientation = p.get("orientation", [part.width, part.length])
            placed_width = float(orientation[0])
            placed_length = float(orientation[1])

            orientation_label = "3D"
            for w, l, label in part.get_valid_base_dimensions(allow_3d_rotation=True):
                if (
                    abs(placed_width - w) <= FLOAT_TOLERANCE
                    and abs(placed_length - l) <= FLOAT_TOLERANCE
                ):
                    orientation_label = label
                    break

            tray_placements.append(
                Placement(
                    part=part,
                    tray_id=tray_id,
                    x=x,
                    y=y,
                    placed_width=placed_width,
                    placed_length=placed_length,
                    orientation_label=orientation_label,
                )
            )

        if tray_placements:
            group_key = tray_placements[0].part.group_key
        else:
            group_key = ("", 0)

        result_trays.append(
            Tray(
                id=tray_id,
                group_key=group_key,
                placements=tray_placements,
                max_width=max_width,
                max_length=max_length,
                max_weight=MAX_TRAY_WEIGHT,
            )
        )

    placed_ids = {p.part.id for t in result_trays for p in t.placements}
    unplaced_parts = [p for p in all_parts if p.id not in placed_ids]

    return PlacementResult(
        algorithm_name=algorithm_name,
        trays=result_trays,
        unplaced_parts=unplaced_parts,
        execution_time_sec=execution_time_sec,
    )


def run_optimizer(
    grouped_details: dict[str, list[dict]],
) -> tuple[PlacementResult, list[Part]]:
    """Runs Participant 2's optimizer per shift group and returns PlacementResult and all Parts."""
    start_time = time.perf_counter()

    all_parts: list[Part] = []
    seen_ids: set[str] = set()
    for group_key in sorted(grouped_details.keys()):
        for detail in grouped_details[group_key]:
            part = detail_to_part(detail)
            if part.id not in seen_ids:
                seen_ids.add(part.id)
                all_parts.append(part)

    all_raw_trays: list[dict] = []
    next_tray_number = 1

    for group_key in sorted(grouped_details.keys()):
        if str(group_key).startswith("unplaced"):
            continue
        group_details = grouped_details[group_key]
        if not group_details:
            continue

        trays = place_trays(list(group_details))
        if trays:
            for tray in trays:
                tray["number"] = next_tray_number
                for p in tray.get("placements", []):
                    p["tray_number"] = next_tray_number
                next_tray_number += 1
                all_raw_trays.append(tray)

    elapsed = time.perf_counter() - start_time

    placement_result = convert_optimizer_trays_to_result(
        trays=all_raw_trays,
        all_parts=all_parts,
        algorithm_name="Participant 2 Optimizer (3D)",
        execution_time_sec=elapsed,
    )

    return placement_result, all_parts
