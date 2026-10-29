from __future__ import annotations

import csv
from pathlib import Path
import random

from baseline.baseline import run_baseline
from common.config import DEFAULT_ISOLATION_GAP
from common.models import Part, Placement, PlacementResult, Tray
from output.exporter import write_output_csv
from output.metrics import (
    calculate_metrics,
    compare_results,
    compute_theoretical_lower_bound,
    format_comparison_table,
)
from validation.validator import validate_placement


PART_NAMES = [
    "Gear Shaft",
    "Steel Flange",
    "Bearing Housing",
    "Hardened Bushing",
    "Support Plate",
    "Power Bracket",
    "Reducer Axle",
    "Thrust Ring",
    "Cylinder Rod",
    "Die Matrix",
]


def generate_mock_parts(
    count: int = 30,
    seed: int = 42,
    profile: str = "standard",
) -> list[Part]:
    rng = random.Random(seed)
    parts: list[Part] = []

    if profile == "multi_group":
        groups = [
            ("2025-05-10", 1),
            ("2025-05-10", 2),
            ("2025-05-11", 1),
            ("2025-05-11", 2),
        ]
    else:
        groups = [
            ("2025-05-10", 1),
            ("2025-05-10", 2),
        ]

    for i in range(1, count + 1):
        name = rng.choice(PART_NAMES)
        order_date, half_day = rng.choice(groups)

        if profile == "heavy":
            length = round(rng.uniform(40.0, 110.0), 1)
            width = round(rng.uniform(40.0, 100.0), 1)
            height = round(rng.uniform(30.0, 80.0), 1)
            weight = round(rng.uniform(55.0, 95.0), 1)
        elif profile == "bulky":
            length = round(rng.uniform(140.0, 240.0), 1)
            width = round(rng.uniform(120.0, 210.0), 1)
            height = round(rng.uniform(40.0, 150.0), 1)
            weight = round(rng.uniform(15.0, 40.0), 1)
        else:
            length = round(rng.uniform(110.0, 210.0), 1)
            width = round(rng.uniform(95.0, 175.0), 1)
            height = round(rng.uniform(35.0, 95.0), 1)
            weight = round(rng.uniform(8.0, 22.0), 1)

        parts.append(
            Part(
                id=f"P-{i:03d}",
                name=name,
                length=length,
                width=width,
                height=height,
                weight=weight,
                order_date=order_date,
                half_day=half_day,
            )
        )

    return parts


def generate_invalid_placement_scenario() -> tuple[PlacementResult, list[Part]]:
    p1 = Part("ERR-01", "Heavy Plate 1", 150.0, 150.0, 50.0, 120.0, "2025-05-10", 1)
    p2 = Part("ERR-02", "Heavy Plate 2", 150.0, 150.0, 50.0, 110.0, "2025-05-10", 1)
    p3 = Part("ERR-03", "Wrong Shift Shaft", 100.0, 80.0, 40.0, 30.0, "2025-05-10", 2)
    p4 = Part("ERR-04", "Edge Bracket", 120.0, 100.0, 40.0, 25.0, "2025-05-10", 1)

    tray = Tray(id=1, group_key=("2025-05-10", 1))
    tray.placements = [
        Placement(part=p1, tray_id=1, x=10.0, y=10.0, placed_width=150.0, placed_length=150.0),
        Placement(part=p2, tray_id=1, x=155.0, y=10.0, placed_width=150.0, placed_length=150.0),
        Placement(part=p3, tray_id=1, x=10.0, y=200.0, placed_width=80.0, placed_length=100.0),
        Placement(part=p4, tray_id=1, x=420.0, y=200.0, placed_width=120.0, placed_length=100.0),
    ]

    result = PlacementResult(
        algorithm_name="BrokenTestPlacement",
        trays=[tray],
        unplaced_parts=[],
        execution_time_sec=0.001,
    )
    return result, [p1, p2, p3, p4]


def test_scenario_1_single_part_placement() -> None:
    part = Part("A_1", "Part A", 120.0, 80.0, 40.0, 25.0, "2025-05-10", 1)
    res = run_baseline([part])
    report = validate_placement(res, original_parts=[part])

    assert report.is_valid
    assert len(res.trays) == 1
    assert len(res.trays[0].placements) == 1
    placed = res.trays[0].placements[0]
    assert placed.x == 5.0 and placed.y == 5.0


def test_scenario_2_quantity_expansion() -> None:
    parts = [
        Part(f"A_{i}", "Part A", 100.0, 80.0, 50.0, 20.0, "2025-05-10", 1)
        for i in range(1, 4)
    ]
    res = run_baseline(parts, isolation_gap=5.0)
    report = validate_placement(res, original_parts=parts, isolation_gap=5.0)

    assert report.is_valid
    assert len(res.trays) == 1
    xs = [p.x for p in res.trays[0].placements]
    assert xs == [5.0, 90.0, 175.0]


def test_scenario_3_weight_limit_split() -> None:
    parts = [
        Part("W_1", "Heavy 1", 80.0, 80.0, 40.0, 85.0, "2025-05-10", 1),
        Part("W_2", "Heavy 2", 80.0, 80.0, 40.0, 85.0, "2025-05-10", 1),
        Part("W_3", "Heavy 3", 80.0, 80.0, 40.0, 85.0, "2025-05-10", 1),
    ]
    res = run_baseline(parts)
    report = validate_placement(res, original_parts=parts)

    assert report.is_valid
    assert len(res.trays) == 2
    assert res.trays[0].total_weight == 170.0
    assert res.trays[1].total_weight == 85.0


def test_scenario_4_area_and_bounds_split() -> None:
    parts = [
        Part(f"B_{i}", "Large Plate", 220.0, 220.0, 40.0, 15.0, "2025-05-10", 1)
        for i in range(1, 6)
    ]
    res = run_baseline(parts, isolation_gap=5.0)
    report = validate_placement(res, original_parts=parts, isolation_gap=5.0)

    assert report.is_valid
    assert len(res.trays) == 2
    assert len(res.trays[0].placements) == 4
    assert len(res.trays[1].placements) == 1


def test_scenario_5_isolation_gap_enforcement() -> None:
    p1 = Part("G_1", "Part 1", 100.0, 100.0, 50.0, 10.0, "2025-05-10", 1)
    p2 = Part("G_2", "Part 2", 100.0, 100.0, 50.0, 10.0, "2025-05-10", 1)

    tray = Tray(id=1, group_key=("2025-05-10", 1))
    tray.placements = [
        Placement(part=p1, tray_id=1, x=0.0, y=0.0, placed_width=100.0, placed_length=100.0),
        Placement(part=p2, tray_id=1, x=103.0, y=0.0, placed_width=100.0, placed_length=100.0),
    ]
    bad_res = PlacementResult(algorithm_name="GapViolation", trays=[tray])
    report = validate_placement(bad_res, original_parts=[p1, p2], isolation_gap=5.0)

    assert not report.is_valid
    assert any(err.code == "ISOLATION_GAP_VIOLATION" for err in report.errors)


def test_scenario_6_3d_orientation_selection() -> None:
    parts = [
        Part(f"C_{i}", "Tall Narrow Plate", 240.0, 240.0, 40.0, 15.0, "2025-05-10", 1)
        for i in range(1, 7)
    ]
    res_2d = run_baseline(parts, allow_3d_rotation=False)
    res_3d = run_baseline(parts, allow_3d_rotation=True)

    assert validate_placement(res_2d, original_parts=parts).is_valid
    assert validate_placement(res_3d, original_parts=parts).is_valid
    assert len(res_3d.trays) < len(res_2d.trays)


def test_scenario_7_half_day_group_isolation() -> None:
    p_am = Part("T_AM", "Morning Order", 100.0, 100.0, 40.0, 20.0, "2025-05-10", 1)
    p_pm = Part("T_PM", "Afternoon Order", 100.0, 100.0, 40.0, 20.0, "2025-05-10", 2)

    res = run_baseline([p_am, p_pm])
    report = validate_placement(res, original_parts=[p_am, p_pm])

    assert report.is_valid
    assert len(res.trays) == 2
    assert {t.group_key for t in res.trays} == {("2025-05-10", 1), ("2025-05-10", 2)}


def test_scenario_8_invalid_input_rejection() -> None:
    overweight_part = Part("OVER-W", "Overweight Part", 100.0, 100.0, 50.0, 250.0, "2025-05-10", 1)
    res = run_baseline([overweight_part])
    report = validate_placement(res, original_parts=[overweight_part])

    assert len(res.unplaced_parts) == 1
    assert not report.is_valid
    assert any(err.code == "UNPLACED_PARTS" for err in report.errors)


def test_validator_detects_out_of_bounds() -> None:
    part = Part("OOB-1", "Boundary Part", 150.0, 100.0, 40.0, 20.0, "2025-05-10", 1)
    tray = Tray(id=1, group_key=part.group_key)
    tray.placements = [
        Placement(part=part, tray_id=1, x=400.0, y=50.0, placed_width=150.0, placed_length=100.0)
    ]
    report = validate_placement(PlacementResult("OOB", [tray]), original_parts=[part])
    assert not report.is_valid
    assert any(e.code == "OUT_OF_BOUNDS" for e in report.errors)


def test_validator_detects_overlap() -> None:
    p1 = Part("OV-1", "Part 1", 120.0, 100.0, 40.0, 20.0, "2025-05-10", 1)
    p2 = Part("OV-2", "Part 2", 120.0, 100.0, 40.0, 20.0, "2025-05-10", 1)
    tray = Tray(id=1, group_key=p1.group_key)
    tray.placements = [
        Placement(part=p1, tray_id=1, x=20.0, y=20.0, placed_width=100.0, placed_length=120.0),
        Placement(part=p2, tray_id=1, x=80.0, y=50.0, placed_width=100.0, placed_length=120.0),
    ]
    report = validate_placement(PlacementResult("Overlap", [tray]), original_parts=[p1, p2])
    assert not report.is_valid
    assert any(e.code == "OVERLAP" for e in report.errors)


def test_validator_detects_weight_limit_exceeded() -> None:
    p1 = Part("WL-1", "Heavy 1", 100.0, 100.0, 40.0, 130.0, "2025-05-10", 1)
    p2 = Part("WL-2", "Heavy 2", 100.0, 100.0, 40.0, 90.0, "2025-05-10", 1)
    tray = Tray(id=1, group_key=p1.group_key)
    tray.placements = [
        Placement(part=p1, tray_id=1, x=0.0, y=0.0, placed_width=100.0, placed_length=100.0),
        Placement(part=p2, tray_id=1, x=150.0, y=0.0, placed_width=100.0, placed_length=100.0),
    ]
    report = validate_placement(PlacementResult("Overweight", [tray]), original_parts=[p1, p2])
    assert not report.is_valid
    assert any(e.code == "WEIGHT_LIMIT_EXCEEDED" for e in report.errors)


def test_validator_detects_group_mismatch() -> None:
    part = Part("GM-1", "Evening Part", 100.0, 80.0, 40.0, 20.0, "2025-05-10", 2)
    tray = Tray(id=1, group_key=("2025-05-10", 1))
    tray.placements = [
        Placement(part=part, tray_id=1, x=0.0, y=0.0, placed_width=80.0, placed_length=100.0)
    ]
    report = validate_placement(PlacementResult("Mismatch", [tray]), original_parts=[part])
    assert not report.is_valid
    assert any(e.code == "GROUP_MISMATCH" for e in report.errors)


def test_validator_detects_invalid_orientation() -> None:
    part = Part("IO-1", "Part", 120.0, 80.0, 40.0, 15.0, "2025-05-10", 1)
    tray = Tray(id=1, group_key=part.group_key)
    tray.placements = [
        Placement(part=part, tray_id=1, x=0.0, y=0.0, placed_width=99.0, placed_length=99.0)
    ]
    report = validate_placement(PlacementResult("BadOrient", [tray]), original_parts=[part])
    assert not report.is_valid
    assert any(e.code == "INVALID_ORIENTATION" for e in report.errors)


def test_validator_detects_duplicates_and_missing_parts() -> None:
    p1 = Part("DM-1", "Part 1", 80.0, 60.0, 30.0, 10.0, "2025-05-10", 1)
    p2 = Part("DM-2", "Part 2", 80.0, 60.0, 30.0, 10.0, "2025-05-10", 1)
    tray = Tray(id=1, group_key=p1.group_key)
    tray.placements = [
        Placement(part=p1, tray_id=1, x=0.0, y=0.0, placed_width=60.0, placed_length=80.0),
        Placement(part=p1, tray_id=1, x=100.0, y=0.0, placed_width=60.0, placed_length=80.0),
    ]
    report = validate_placement(PlacementResult("DupMissing", [tray]), original_parts=[p1, p2])
    codes = {e.code for e in report.errors}
    assert "DUPLICATE_PLACEMENT" in codes
    assert "MISSING_PARTS" in codes


def test_baseline_full_profiles_validation() -> None:
    for profile in ("standard", "heavy", "bulky", "multi_group"):
        parts = generate_mock_parts(count=25, seed=10, profile=profile)
        res = run_baseline(parts, isolation_gap=DEFAULT_ISOLATION_GAP)
        report = validate_placement(res, original_parts=parts, isolation_gap=DEFAULT_ISOLATION_GAP)
        assert report.is_valid, f"Profile {profile} failed validation: {report.summary()}"


def test_theoretical_lower_bound_and_metrics() -> None:
    parts = generate_mock_parts(count=35, seed=42, profile="standard")
    res = run_baseline(parts)
    metrics = calculate_metrics(res, original_parts=parts)
    n_lb = compute_theoretical_lower_bound(parts)

    assert n_lb >= 1
    assert metrics.total_trays >= n_lb
    assert metrics.placed_parts_count == 35
    assert metrics.constraint_violations_count == 0


def test_comparison_report_and_table_formatting() -> None:
    parts = generate_mock_parts(count=35, seed=42, profile="standard")
    base_res = run_baseline(parts, allow_3d_rotation=False, sort_decreasing=False)
    opt_res = run_baseline(parts, allow_3d_rotation=True, sort_decreasing=True)

    comparison = compare_results(base_res, opt_res, original_parts=parts)
    table_text = format_comparison_table(comparison)

    assert comparison.trays_saved == 3
    assert round(comparison.tray_savings_pct, 2) == 42.86
    assert "Parts Placed" in table_text
    assert "Constraint Violations" in table_text


def test_exporter_writes_valid_csv(tmp_path: Path) -> None:
    parts = generate_mock_parts(count=12, seed=7, profile="standard")
    res = run_baseline(parts)
    csv_file = tmp_path / "test_output.csv"

    assert write_output_csv(csv_file, res) is True
    assert csv_file.exists()

    with csv_file.open(mode="r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    assert len(rows) == len(parts)
    for row in rows:
        assert len(row) == 5
        tray_id, part_name, order_time, x, y = row
        assert int(tray_id) >= 1
        assert part_name in PART_NAMES
        assert float(x) >= 5.0
        assert float(y) >= 5.0
