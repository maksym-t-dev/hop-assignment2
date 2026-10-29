from __future__ import annotations

from datetime import datetime
from pathlib import Path

from common.models import Part
from input.input_loader import load_details
from input.validator_input import prepare
from optimizer.adapter import (
    convert_optimizer_trays_to_result,
    detail_to_part,
    run_optimizer,
)
from optimizer.optimization import place_trays
from validation.validator import validate_placement


def test_detail_to_part_with_datetime() -> None:
    dt = datetime(2026, 10, 25, 9, 30, 0)
    detail = {
        "order_id": "ORD-1",
        "part_name": "Bracket A",
        "length": 150.0,
        "width": 120.0,
        "height": 40.0,
        "weight": 35.0,
        "order_time": dt,
    }
    part = detail_to_part(detail)

    assert part.id == "ORD-1"
    assert part.name == "Bracket A"
    assert part.length == 150.0
    assert part.width == 120.0
    assert part.height == 40.0
    assert part.weight == 35.0
    assert part.order_date == "2026-10-25"
    assert part.half_day == 1


def test_detail_to_part_with_group_pm() -> None:
    detail = {
        "order_id": "ORD-2",
        "part_name": "Flange B",
        "length": 100.0,
        "width": 100.0,
        "height": 50.0,
        "weight": 20.0,
        "group": "2026-10-25_PM",
    }
    part = detail_to_part(detail)

    assert part.order_date == "2026-10-25"
    assert part.half_day == 2


def test_convert_optimizer_trays_to_result_safe_coordinates() -> None:
    part = Part("P-1", "Plate", 120.0, 80.0, 40.0, 25.0, "2026-10-25", 1)
    raw_trays = [
        {
            "number": 1,
            "dimensions": [500, 500],
            "weight": 25.0,
            "placements": [
                {
                    "detail": {"order_id": "P-1"},
                    "tray_number": 1,
                    "cordination": {"x": 5.0, "y": 5.0},
                    "orientation": [120.0, 80.0],
                    "weight": 25.0,
                }
            ],
        }
    ]

    result = convert_optimizer_trays_to_result(raw_trays, [part])
    assert len(result.trays) == 1
    assert len(result.trays[0].placements) == 1
    placement = result.trays[0].placements[0]
    assert placement.x == 5.0
    assert placement.y == 5.0
    assert placement.placed_width == 120.0
    assert placement.placed_length == 80.0
    assert placement.part == part
    assert len(result.unplaced_parts) == 0


def test_run_optimizer_shift_tray_numbering_and_validation() -> None:
    details = [
        {
            "order_id": "AM-1",
            "part_name": "Part 1",
            "length": 150.0,
            "width": 120.0,
            "height": 40.0,
            "weight": 30.0,
            "order_time": datetime(2026, 10, 25, 8, 0, 0),
        },
        {
            "order_id": "PM-1",
            "part_name": "Part 2",
            "length": 150.0,
            "width": 120.0,
            "height": 40.0,
            "weight": 30.0,
            "order_time": datetime(2026, 10, 25, 14, 0, 0),
        },
    ]
    grouped = prepare(details)
    result, parts = run_optimizer(grouped)

    assert len(parts) == 2
    assert len(result.trays) == 2
    assert result.trays[0].id == 1
    assert result.trays[1].id == 1
    assert result.trays[0].shift_tray_id == 1
    assert result.trays[1].shift_tray_id == 1
    assert result.trays[0].placements[0].tray_id == 1
    assert result.trays[1].placements[0].tray_id == 1
    assert result.trays[0].placements[0].shift_tray_id == 1
    assert result.trays[1].placements[0].shift_tray_id == 1

    assert result.trays[0].group_key == ("2026-10-25", 1)
    assert result.trays[1].group_key == ("2026-10-25", 2)

    report = validate_placement(result, original_parts=parts)
    assert report.is_valid


def test_run_optimizer_empty_input() -> None:
    result, parts = run_optimizer({})
    assert len(parts) == 0
    assert len(result.trays) == 0
    assert len(result.unplaced_parts) == 0


def test_convert_optimizer_trays_with_unplaced_parts() -> None:
    part1 = Part("P-1", "Plate 1", 120.0, 80.0, 40.0, 25.0, "2026-10-25", 1)
    part2 = Part("P-2", "Plate 2", 120.0, 80.0, 40.0, 25.0, "2026-10-25", 1)
    raw_trays = [
        {
            "number": 1,
            "dimensions": [500, 500],
            "weight": 25.0,
            "placements": [
                {
                    "detail": {"order_id": "P-1"},
                    "tray_number": 1,
                    "cordination": {"x": 5.0, "y": 5.0},
                    "orientation": [120.0, 80.0],
                    "weight": 25.0,
                }
            ],
        }
    ]

    result = convert_optimizer_trays_to_result(raw_trays, [part1, part2])
    assert len(result.trays) == 1
    assert len(result.unplaced_parts) == 1
    assert result.unplaced_parts[0].id == "P-2"


def test_place_trays_skips_invalid_details_without_value_error() -> None:
    mixed_details = [
        {
            "order_id": "TOO-BIG",
            "part_name": "Giant Frame",
            "length": 600.0,
            "width": 600.0,
            "height": 50.0,
            "weight": 50.0,
            "order_time": datetime(2025, 5, 10, 8, 0, 0),
        },
        {
            "order_id": "OVERWEIGHT",
            "part_name": "Heavy Core",
            "length": 100.0,
            "width": 100.0,
            "height": 50.0,
            "weight": 350.0,
            "order_time": datetime(2025, 5, 10, 8, 0, 0),
        },
        {
            "order_id": "VALID-1",
            "part_name": "Normal Plate",
            "length": 150.0,
            "width": 120.0,
            "height": 40.0,
            "weight": 35.0,
            "order_time": datetime(2025, 5, 10, 8, 0, 0),
        },
    ]
    trays = place_trays(mixed_details)
    assert trays is not None
    assert len(trays) == 1
    assert len(trays[0]["placements"]) == 1
    assert trays[0]["placements"][0]["detail"]["order_id"] == "VALID-1"


def test_place_trays_shift_isolation_mixed_shifts() -> None:
    mixed_shifts = [
        {
            "order_id": "AM-1",
            "part_name": "Part AM 1",
            "length": 120.0,
            "width": 100.0,
            "height": 40.0,
            "weight": 30.0,
            "order_time": datetime(2025, 5, 10, 9, 0, 0),
        },
        {
            "order_id": "PM-1",
            "part_name": "Part PM 1",
            "length": 120.0,
            "width": 100.0,
            "height": 40.0,
            "weight": 30.0,
            "order_time": datetime(2025, 5, 10, 15, 0, 0),
        },
        {
            "order_id": "AM-2",
            "part_name": "Part AM 2",
            "length": 120.0,
            "width": 100.0,
            "height": 40.0,
            "weight": 30.0,
            "order_time": datetime(2025, 5, 10, 10, 0, 0),
        },
    ]
    trays = place_trays(mixed_shifts)
    assert trays is not None
    assert len(trays) == 2
    assert trays[0]["number"] == 1
    assert trays[1]["number"] == 2

    am_ids = {p["detail"]["order_id"] for p in trays[0]["placements"]}
    pm_ids = {p["detail"]["order_id"] for p in trays[1]["placements"]}
    assert am_ids == {"AM-1", "AM-2"}
    assert pm_ids == {"PM-1"}


def test_validator_input_preserves_rejected_parts() -> None:
    details = [
        {
            "order_id": "OK-1",
            "part_name": "Small",
            "length": 100.0,
            "width": 100.0,
            "height": 50.0,
            "weight": 20.0,
            "order_time": datetime(2025, 5, 10, 8, 0, 0),
        },
        {
            "order_id": "BAD-HEAVY",
            "part_name": "SuperHeavy",
            "length": 100.0,
            "width": 100.0,
            "height": 50.0,
            "weight": 250.0,
            "order_time": datetime(2025, 5, 10, 8, 0, 0),
        },
        {
            "order_id": "BAD-BIG",
            "part_name": "SuperBig",
            "length": 600.0,
            "width": 600.0,
            "height": 50.0,
            "weight": 20.0,
            "order_time": datetime(2025, 5, 10, 8, 0, 0),
        },
    ]
    grouped = prepare(details)
    assert "2025-05-10_AM" in grouped
    assert "unplaced:overweight" in grouped
    assert "unplaced:too_big" in grouped
    assert len(grouped["unplaced:overweight"]) == 1
    assert grouped["unplaced:overweight"][0]["order_id"] == "BAD-HEAVY"
    assert len(grouped["unplaced:too_big"]) == 1
    assert grouped["unplaced:too_big"][0]["order_id"] == "BAD-BIG"

    result, parts = run_optimizer(grouped)
    assert len(parts) == 3
    assert len(result.trays) == 1
    assert len(result.unplaced_parts) == 2
    unplaced_ids = {p.id for p in result.unplaced_parts}
    assert unplaced_ids == {"BAD-HEAVY", "BAD-BIG"}


def test_input_loader_formats_and_header_autodetect(tmp_path: Path) -> None:
    sample_csv = tmp_path / "mixed.csv"
    sample_csv.write_text(
        "Part, Dimensions, Weight, Quantity, Date_Time\n"
        "PartA, 100x100x50, 20.0, 2, 2025-05-10 08:30:00\n"
        "PartB, 120x80x40, 15.0, 1, 2025-05-10 14:00\n",
        encoding="utf-8",
    )
    loaded = load_details(sample_csv)
    assert len(loaded) == 3
    assert loaded[0]["part_name"] == "PartA"
    assert loaded[0]["order_time"] == datetime(2025, 5, 10, 8, 30, 0)
    assert loaded[2]["part_name"] == "PartB"
    assert loaded[2]["order_time"] == datetime(2025, 5, 10, 14, 0, 0)


def test_load_test_data_csv() -> None:
    loaded = load_details("tests/test_data.csv")
    assert len(loaded) == 18
    grouped = prepare(loaded)
    result, parts = run_optimizer(grouped)
    assert len(parts) == 18
    assert len(result.trays) == 4
    assert len(result.unplaced_parts) == 0
    report = validate_placement(result, original_parts=parts)
    assert report.is_valid
