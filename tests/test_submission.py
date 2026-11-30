"""Regression checks for assignment requirements and previously missed input cases."""
import csv
from datetime import datetime
from pathlib import Path
import random
import subprocess
import sys

import pytest

from baseline.baseline import run_baseline
from common.models import Part, Placement, PlacementResult, Tray
from input.input_loader import LoadError, load_details
from input.validator_input import prepare
from optimizer.adapter import run_optimizer
from output.exporter import write_output_csv
from validation.validator import validate_placement


@pytest.mark.parametrize("row", [
    "A,not-dimensions,2,1,2025-09-16 08:00:00",
    "A,10x10x10,nan,1,2025-09-16 08:00:00",
    "A,infx10x10,2,1,2025-09-16 08:00:00",
    "A,10x10x10,2,0,2025-09-16 08:00:00",
    "A,10x10x10,2,1,invalid-date",
    "A,10x10x10",
])
def test_invalid_first_row_is_not_silently_skipped(tmp_path, row):
    source = tmp_path / "orders.csv"
    source.write_text(row + "\n", encoding="utf-8")
    with pytest.raises(LoadError):
        load_details(source)


def test_quantity_midday_and_date_boundaries(tmp_path):
    source = tmp_path / "orders.csv"
    source.write_text(
        "\ufeffA,20x20x10,2,3,2025-09-16 11:59:59\n"
        "B,20x20x10,2,1,2025-09-16 12:00:00\n"
        "C,20x20x10,2,1,2025-09-17 00:00:00\n", encoding="utf-8"
    )
    details = load_details(source)
    assert len(details) == 5
    assert len({d['order_id'] for d in details}) == 5
    result, parts = run_optimizer(prepare(details))
    assert len(result.trays) == 3
    assert [t.id for t in result.trays] == [1, 1, 1]
    assert validate_placement(result, parts).is_valid


@pytest.mark.parametrize("seed", range(10))
def test_fair_comparison_for_geometry_and_weight_profiles(seed):
    rng = random.Random(seed)
    details = []
    for index in range(40):
        # Cubes make rotations irrelevant: the test also exercises spatial packing.
        size = rng.randint(60, 240)
        details.append(dict(
            order_id=str(index), part_name=f"P{index}", length=size, width=size,
            height=size, weight=rng.choice([2, 5, 20, 80]),
            order_time=datetime(2025, 9, 16, 8 if index < 20 else 14),
        ))
    optimized, parts = run_optimizer(prepare(details))
    baseline = run_baseline(parts, allow_3d_rotation=True)
    assert validate_placement(optimized, parts).is_valid
    assert validate_placement(baseline, parts).is_valid
    assert len(optimized.trays) <= len(baseline.trays)


def test_nonfinite_placement_is_rejected_before_export(tmp_path):
    part = Part('1', 'A', 20, 20, 20, 2, '2025-09-16', 1)
    tray = Tray(1, part.group_key, [Placement(part, 1, float('nan'), 5, 20, 20)])
    result = PlacementResult('broken', [tray])
    assert not validate_placement(result, [part]).is_valid
    with pytest.raises(ValueError):
        write_output_csv(tmp_path / 'invalid.csv', result)
    assert not (tmp_path / 'invalid.csv').exists()


def test_duplicate_physical_ids_are_not_discarded():
    detail = dict(order_id='same', part_name='A', length=20, width=20,
                  height=20, weight=2, order_time=datetime(2025, 9, 16, 8))
    with pytest.raises(ValueError, match='Duplicate'):
        run_optimizer({'2025-09-16_AM': [detail, dict(detail)]})


def test_real_cli_and_required_csv_format(tmp_path):
    source = tmp_path / 'orders.csv'
    source.write_text('MR-009,40x30x10,8,4,2025-09-16 01:40:17\n', encoding='utf-8')
    script = Path(__file__).resolve().parents[1] / 'main.py'
    run = subprocess.run([sys.executable, str(script), str(source)], cwd=tmp_path,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    for name in ('output_baseline.csv', 'output_optimized.csv'):
        with (tmp_path / name).open(newline='') as stream:
            rows = list(csv.reader(stream))
        assert len(rows) == 4
        assert all(len(row) == 5 for row in rows)
        assert all(row[1:3] == ['MR-009', '2025-09-16 01:40:17'] for row in rows)
