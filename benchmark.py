"""Reproducible comparison: python benchmark.py [orders.csv]."""
from datetime import datetime
from pathlib import Path
import random
import sys

from baseline.baseline import run_baseline
from input.input_loader import load_details
from input.validator_input import prepare
from optimizer.adapter import run_optimizer
from output.metrics import calculate_metrics
from validation.validator import validate_placement


def generated(profile, seed=42, count=120):
    rng = random.Random(seed)
    details = []
    for index in range(count):
        if profile == 'geometry':
            sides = [rng.randint(100, 240)] * 3
            weight = rng.randint(1, 4)
        elif profile == 'weight':
            sides = [rng.randint(10, 40) for _ in range(3)]
            weight = rng.randint(40, 120)
        else:
            sides = [rng.randint(40, 240) for _ in range(3)]
            weight = rng.randint(5, 60)
        details.append(dict(
            order_id=f'{profile}-{index}', part_name=f'P{index}',
            length=sides[0], width=sides[1], height=sides[2], weight=weight,
            order_time=datetime(2025, 9, 16, 8 if index < count // 2 else 14),
        ))
    return details


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / 'data/a2v3.csv'
    datasets = [(path.name, load_details(path))]
    datasets.extend((profile, generated(profile)) for profile in ('geometry', 'weight', 'mixed'))
    print('Dataset | Parts | Baseline 3D | Optimized | Lower bound | Savings | Area B/O | Violations')
    for label, details in datasets:
        optimized, parts = run_optimizer(prepare(details))
        baseline = run_baseline(parts, allow_3d_rotation=True)
        for result in (baseline, optimized):
            report = validate_placement(result, parts)
            if not report.is_valid:
                raise ValueError(report.summary())
        b = calculate_metrics(baseline, parts)
        o = calculate_metrics(optimized, parts)
        savings = 100 * (b.total_trays - o.total_trays) / b.total_trays if b.total_trays else 0
        print(f'{label} | {len(parts)} | {b.total_trays} | {o.total_trays} | '
              f'{o.theoretical_min_trays} | {savings:.2f}% | '
              f'{b.avg_area_utilization_pct:.2f}/{o.avg_area_utilization_pct:.2f}% | 0')


if __name__ == '__main__':
    main()
