from __future__ import annotations

import sys

from baseline.baseline import run_baseline
from common.config import DEFAULT_ISOLATION_GAP
from output.exporter import write_output_csv
from output.metrics import (
    compare_results,
    format_comparison_table,
    format_single_result_summary,
)
from tests.test_participant3 import (
    generate_invalid_placement_scenario,
    generate_mock_parts,
)
from validation.validator import validate_placement


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 84)
    print("PARTICIPANT 3 MODULE DEMO: VALIDATION, BASELINE, METRICS & CSV EXPORT")
    print("=" * 84)

    parts = generate_mock_parts(count=35, seed=42, profile="standard")
    print(f"\n[1] Generated input 3D parts: {len(parts)} pcs")
    print(f"    Minimum isolation gap between parts: {DEFAULT_ISOLATION_GAP:.1f} cm")

    baseline_result = run_baseline(
        parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
        allow_3d_rotation=False,
        sort_decreasing=False,
        algorithm_name="Baseline Shelf First-Fit (2D)",
    )

    print("\n[2] Validating Baseline placement result:")
    report = validate_placement(
        baseline_result,
        original_parts=parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    print(report.summary())

    print("\n[3] Detailed tray summary (Baseline):")
    print(format_single_result_summary(baseline_result, original_parts=parts))

    optimized_demo_result = run_baseline(
        parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
        allow_3d_rotation=True,
        sort_decreasing=True,
        algorithm_name="Baseline Shelf First-Fit (3D)",
    )
    opt_report = validate_placement(
        optimized_demo_result,
        original_parts=parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    assert opt_report.is_valid, "Optimized placement must pass validation!"

    print("\n[4] Comparing 2D Baseline vs 3D Orientation + Decreasing Sort:")
    comparison_report = compare_results(baseline_result, optimized_demo_result, original_parts=parts)
    print(format_comparison_table(comparison_report))

    print("\n[5] Testing validator on an invalid placement scenario:")
    broken_result, broken_parts = generate_invalid_placement_scenario()
    broken_report = validate_placement(
        broken_result,
        original_parts=broken_parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    print(broken_report.summary())

    output_file = "output_baseline.csv"
    saved = write_output_csv(output_file, baseline_result)
    print(f"\n[6] Exporting Baseline placement to CSV ({output_file}): {'SUCCESS' if saved else 'FAILED'}")


if __name__ == "__main__":
    main()
