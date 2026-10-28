from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from baseline.baseline import run_baseline
from common.config import (
    DEFAULT_ISOLATION_GAP,
    FLOAT_TOLERANCE,
    MAX_TRAY_WEIGHT,
    TRAY_LENGTH,
    TRAY_WIDTH,
)
from common.models import Part, PlacementResult
from input.input_loader import load_details
from input.validator_input import prepare
from optimizer.adapter import run_optimizer
from output.exporter import CSV_HEADERS, write_output_csv
from output.metrics import compare_results
from validation.validator import _intervals_distance, validate_placement


def generate_realistic_manufacturing_dataset() -> list[dict]:
    shifts = [
        ("2026-11-01", 1, datetime(2026, 11, 1, 8, 30)),
        ("2026-11-01", 2, datetime(2026, 11, 1, 14, 0)),
        ("2026-11-02", 1, datetime(2026, 11, 2, 9, 0)),
        ("2026-11-02", 2, datetime(2026, 11, 2, 15, 30)),
    ]

    details: list[dict] = []
    counter = 1
    for date_str, half_day, base_dt in shifts:
        catalog = [
            ("Heavy Cast Base", 110.0, 90.0, 50.0, 110.0, 1),
            ("Tall Flange Block", 240.0, 240.0, 40.0, 15.0, 5),
            ("Turbine Shaft", 320.0, 60.0, 60.0, 25.0, 2),
            ("Precision Plate", 180.0, 140.0, 25.0, 18.0, 2),
            ("Compact Bracket", 80.0, 70.0, 45.0, 12.0, 3),
            ("Thrust Ring", 60.0, 60.0, 30.0, 6.0, 4),
        ]
        for name, l, w, h, wt, qty in catalog:
            for _ in range(qty):
                details.append({
                    "order_id": f"P-{counter:03d}",
                    "part_name": name,
                    "length": l,
                    "width": w,
                    "height": h,
                    "weight": wt,
                    "order_time": base_dt,
                })
                counter += 1
    return details


def test_realistic_manufacturing_workload(tmp_path: Path) -> None:
    dataset = generate_realistic_manufacturing_dataset()
    assert len(dataset) == 68

    grouped = prepare(dataset, strategy="area_desc")
    assert len(grouped) == 4

    opt_result, parts = run_optimizer(grouped)
    assert len(parts) == 68
    assert len(opt_result.trays) == 8
    assert len(opt_result.unplaced_parts) == 0

    opt_report = validate_placement(
        opt_result,
        original_parts=parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    assert opt_report.is_valid is True
    assert len(opt_report.errors) == 0
    assert opt_report.checked_parts_count == 68

    baseline_result = run_baseline(
        parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
        allow_3d_rotation=False,
        sort_decreasing=False,
        algorithm_name="Baseline Shelf First-Fit (2D)",
    )
    assert len(baseline_result.trays) == 12
    assert len(baseline_result.unplaced_parts) == 0

    baseline_report = validate_placement(
        baseline_result,
        original_parts=parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    assert baseline_report.is_valid is True
    assert len(baseline_report.errors) == 0
    assert baseline_report.checked_parts_count == 68

    comparison = compare_results(baseline_result, opt_result, original_parts=parts)
    assert comparison.baseline_metrics.total_trays == 12
    assert comparison.optimized_metrics.total_trays == 8
    assert comparison.trays_saved == 4
    assert round(comparison.tray_savings_pct, 2) == 33.33
    assert comparison.optimized_metrics.placed_parts_count == 68
    assert comparison.baseline_metrics.placed_parts_count == 68
    assert comparison.optimized_metrics.unplaced_parts_count == 0
    assert comparison.baseline_metrics.unplaced_parts_count == 0
    assert comparison.optimized_metrics.constraint_violations_count == 0
    assert comparison.baseline_metrics.constraint_violations_count == 0
    assert comparison.optimized_metrics.avg_weight_utilization_pct > 80.0

    opt_csv = tmp_path / "realistic_optimized.csv"
    base_csv = tmp_path / "realistic_baseline.csv"

    assert write_output_csv(opt_csv, opt_result) is True
    assert write_output_csv(base_csv, baseline_result) is True

    for csv_file, expected_count in ((opt_csv, 68), (base_csv, 68)):
        with csv_file.open(mode="r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            headers = next(reader)
            assert headers == CSV_HEADERS
            rows = list(reader)
            assert len(rows) == expected_count


def test_physical_and_industrial_constraints_exhaustive() -> None:
    dataset = generate_realistic_manufacturing_dataset()
    grouped = prepare(dataset, strategy="area_desc")
    opt_result, parts = run_optimizer(grouped)
    baseline_result = run_baseline(parts, allow_3d_rotation=False)

    for result in (opt_result, baseline_result):
        placed_ids: list[str] = []

        for tray in result.trays:
            assert tray.max_width == TRAY_WIDTH
            assert tray.max_length == TRAY_LENGTH
            assert tray.max_weight == MAX_TRAY_WEIGHT

            tray_weight = sum(p.part.weight for p in tray.placements)
            assert tray_weight <= MAX_TRAY_WEIGHT + FLOAT_TOLERANCE
            assert abs(tray.total_weight - tray_weight) <= FLOAT_TOLERANCE

            for p in tray.placements:
                placed_ids.append(p.part.id)
                assert p.x >= -FLOAT_TOLERANCE
                assert p.y >= -FLOAT_TOLERANCE
                assert p.x_max <= TRAY_WIDTH + FLOAT_TOLERANCE
                assert p.y_max <= TRAY_LENGTH + FLOAT_TOLERANCE
                assert p.part.group_key == tray.group_key
                assert p.part.is_valid_footprint(p.placed_width, p.placed_length) is True

            placements = tray.placements
            for i, p1 in enumerate(placements):
                for p2 in placements[i + 1 :]:
                    dx = _intervals_distance(p1.x, p1.x_max, p2.x, p2.x_max)
                    dy = _intervals_distance(p1.y, p1.y_max, p2.y, p2.y_max)
                    separation = max(dx, dy)
                    assert separation + FLOAT_TOLERANCE >= DEFAULT_ISOLATION_GAP

        assert sorted(placed_ids) == sorted(p.id for p in parts)
        assert len(result.unplaced_parts) == 0


def test_edge_case_3d_rotation_oversized_flat_dimension() -> None:
    oversized_part_detail = [{
        "order_id": "EDGE-3D-ROTATE",
        "part_name": "Long Heavy Bar",
        "length": 480.0,
        "width": 600.0,
        "height": 50.0,
        "weight": 85.0,
        "order_time": datetime(2026, 11, 1, 8, 30),
    }]

    grouped = prepare(oversized_part_detail)
    opt_result, parts = run_optimizer(grouped)

    assert len(parts) == 1
    assert len(opt_result.trays) == 1
    assert len(opt_result.unplaced_parts) == 0

    placement = opt_result.trays[0].placements[0]
    assert max(placement.placed_width, placement.placed_length) <= 500.0
    assert placement.x >= 0.0 and placement.y >= 0.0
    assert placement.x_max <= 500.0 and placement.y_max <= 500.0

    report = validate_placement(opt_result, original_parts=parts)
    assert report.is_valid is True
    assert len(report.errors) == 0

    base_2d = run_baseline(parts, allow_3d_rotation=False)
    assert len(base_2d.trays) == 0
    assert len(base_2d.unplaced_parts) == 1
    assert base_2d.unplaced_parts[0].id == "EDGE-3D-ROTATE"

    base_3d = run_baseline(parts, allow_3d_rotation=True)
    assert len(base_3d.trays) == 1
    assert len(base_3d.unplaced_parts) == 0
    base_3d_report = validate_placement(base_3d, original_parts=parts)
    assert base_3d_report.is_valid is True


def test_edge_case_near_weight_limit() -> None:
    weight_details = [
        {
            "order_id": "HEAVY-195",
            "part_name": "Near Capacity Block",
            "length": 150.0,
            "width": 120.0,
            "height": 60.0,
            "weight": 195.0,
            "order_time": datetime(2026, 11, 1, 8, 0),
        },
        {
            "order_id": "SMALL-10",
            "part_name": "Extra Bracket",
            "length": 60.0,
            "width": 50.0,
            "height": 40.0,
            "weight": 10.0,
            "order_time": datetime(2026, 11, 1, 8, 30),
        },
        {
            "order_id": "MAX-200",
            "part_name": "Exactly 200kg Block",
            "length": 140.0,
            "width": 110.0,
            "height": 55.0,
            "weight": 200.0,
            "order_time": datetime(2026, 11, 1, 9, 0),
        },
        {
            "order_id": "OVER-205",
            "part_name": "Overweight Reject",
            "length": 100.0,
            "width": 100.0,
            "height": 50.0,
            "weight": 205.0,
            "order_time": datetime(2026, 11, 1, 9, 30),
        },
    ]

    grouped = prepare(weight_details)
    opt_result, parts = run_optimizer(grouped)

    assert len(parts) == 4
    assert len(opt_result.trays) == 3
    assert len(opt_result.unplaced_parts) == 1
    assert opt_result.unplaced_parts[0].id == "OVER-205"

    for tray in opt_result.trays:
        assert tray.total_weight <= MAX_TRAY_WEIGHT

    tray_part_ids = [{p.part.id for p in tray.placements} for tray in opt_result.trays]
    assert {"HEAVY-195"} in tray_part_ids
    assert {"SMALL-10"} in tray_part_ids
    assert {"MAX-200"} in tray_part_ids

    valid_parts = [p for p in parts if p.id != "OVER-205"]
    cleaned_result = PlacementResult(
        algorithm_name=opt_result.algorithm_name,
        trays=opt_result.trays,
        unplaced_parts=[],
        execution_time_sec=opt_result.execution_time_sec,
    )
    report = validate_placement(cleaned_result, original_parts=valid_parts)
    assert report.is_valid is True


def test_csv_export_roundtrip_verification(tmp_path: Path) -> None:
    dataset = generate_realistic_manufacturing_dataset()
    grouped = prepare(dataset, strategy="area_desc")
    opt_result, parts = run_optimizer(grouped)

    csv_file = tmp_path / "roundtrip.csv"
    assert write_output_csv(csv_file, opt_result) is True
    assert csv_file.exists()

    with csv_file.open(mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        assert headers == CSV_HEADERS
        rows = list(reader)

    assert len(rows) == 68

    parts_dict = {p.id: p for p in parts}
    for row in rows:
        tray_id = int(row[0])
        order_date = row[1]
        half_day = int(row[2])
        part_id = row[3]
        part_name = row[4]
        x = float(row[5])
        y = float(row[6])
        placed_width = float(row[7])
        placed_length = float(row[8])
        x_max = float(row[9])
        y_max = float(row[10])
        orientation = row[11]
        weight = float(row[12])
        orig_length = float(row[13])
        orig_width = float(row[14])
        orig_height = float(row[15])

        assert tray_id in range(1, 9)
        assert part_id in parts_dict
        part = parts_dict[part_id]

        assert part.name == part_name
        assert part.order_date == order_date
        assert part.half_day == half_day
        assert abs(part.weight - weight) <= FLOAT_TOLERANCE
        assert abs(part.length - orig_length) <= FLOAT_TOLERANCE
        assert abs(part.width - orig_width) <= FLOAT_TOLERANCE
        assert abs(part.height - orig_height) <= FLOAT_TOLERANCE

        assert x >= 0.0 and y >= 0.0
        assert x_max <= 500.0 + FLOAT_TOLERANCE
        assert y_max <= 500.0 + FLOAT_TOLERANCE
        assert abs(x + placed_width - x_max) <= 1e-4
        assert abs(y + placed_length - y_max) <= 1e-4
        assert orientation != ""


def test_main_pipeline_from_csv(tmp_path: Path) -> None:
    orders_csv = tmp_path / "batch_orders.csv"
    with orders_csv.open(mode="w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Part", "Dimensions", "Weight", "Quantity", "Date_Time"])
        writer.writerow(["Heavy Cast Base", "110x90x50", "110.0", "4", "2026-11-01 08:30:00"])
        writer.writerow(["Tall Flange Block", "240x240x40", "15.0", "20", "2026-11-01 10:00:00"])
        writer.writerow(["Turbine Shaft", "320x60x60", "25.0", "8", "2026-11-01 14:00:00"])
        writer.writerow(["Precision Plate", "180x140x25", "18.0", "8", "2026-11-01 16:30:00"])
        writer.writerow(["Compact Bracket", "80x70x45", "12.0", "12", "2026-11-02 09:00:00"])
        writer.writerow(["Thrust Ring", "60x60x30", "6.0", "16", "2026-11-02 15:00:00"])

    loaded = load_details(orders_csv, has_header=True)
    assert len(loaded) == 68

    grouped = prepare(loaded, strategy="area_desc")
    opt_result, parts = run_optimizer(grouped)
    assert len(parts) == 68
    assert len(opt_result.trays) > 0

    baseline_result = run_baseline(
        parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
        allow_3d_rotation=False,
    )
    assert len(baseline_result.trays) > 0

    opt_report = validate_placement(opt_result, original_parts=parts)
    assert opt_report.is_valid is True

    base_report = validate_placement(baseline_result, original_parts=parts)
    assert base_report.is_valid is True

    comparison = compare_results(baseline_result, opt_result, original_parts=parts)
    assert comparison.optimized_metrics.total_trays <= comparison.baseline_metrics.total_trays
    assert comparison.optimized_metrics.constraint_violations_count == 0
    assert comparison.baseline_metrics.constraint_violations_count == 0
