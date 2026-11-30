from __future__ import annotations

import csv
from pathlib import Path

from common.models import PlacementResult
from validation.validator import validate_placement

CSV_HEADERS: list[str] = [
    "tray_id",
    "part_name",
    "order_time",
    "x",
    "y",
]


def format_coordinate(value: float) -> str:
    rounded = round(value)
    if abs(value - rounded) < 1e-6:
        return str(int(rounded))
    formatted = f"{value:.4f}".rstrip("0").rstrip(".")
    return formatted


def write_output_csv(file_path: str | Path, result: PlacementResult) -> bool:
    report = validate_placement(result)
    if not report.is_valid:
        raise ValueError("Cannot export invalid placement: " + report.summary())
    output_path = Path(file_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open(mode="w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file, delimiter=",")
        for tray in result.trays:
            tray_num = tray.shift_tray_id if tray.shift_tray_id > 0 else tray.id
            for placement in tray.placements:
                part = placement.part
                order_time = part.order_time_str
                if not order_time and part.order_time is not None:
                    order_time = part.order_time.strftime("%Y-%m-%d %H:%M:%S")
                if not order_time:
                    order_time = f"{part.order_date} 00:00:00"

                writer.writerow(
                    [
                        tray_num,
                        part.name,
                        order_time,
                        format_coordinate(placement.x),
                        format_coordinate(placement.y),
                    ]
                )

    return True
