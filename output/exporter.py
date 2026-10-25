from __future__ import annotations

import csv
from pathlib import Path

from common.models import PlacementResult


CSV_HEADERS = [
    "tray_id",
    "order_date",
    "half_day",
    "part_id",
    "part_name",
    "x_cm",
    "y_cm",
    "placed_width_cm",
    "placed_length_cm",
    "x_max_cm",
    "y_max_cm",
    "orientation",
    "weight_kg",
    "orig_length_cm",
    "orig_width_cm",
    "orig_height_cm",
]


def write_output_csv(filename: str | Path, result: PlacementResult) -> bool:
    output_path = Path(filename)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open(mode="w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.writer(csv_file, delimiter=",")
        writer.writerow(CSV_HEADERS)

        for tray in result.trays:
            for placement in tray.placements:
                part = placement.part
                writer.writerow(
                    [
                        tray.id,
                        part.order_date,
                        part.half_day,
                        part.id,
                        part.name,
                        f"{placement.x:.2f}",
                        f"{placement.y:.2f}",
                        f"{placement.placed_width:.2f}",
                        f"{placement.placed_length:.2f}",
                        f"{placement.x_max:.2f}",
                        f"{placement.y_max:.2f}",
                        placement.orientation_label,
                        f"{part.weight:.2f}",
                        f"{part.length:.2f}",
                        f"{part.width:.2f}",
                        f"{part.height:.2f}",
                    ]
                )

    return True
