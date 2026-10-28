from __future__ import annotations

from pathlib import Path
import sys

from baseline.baseline import run_baseline
from common.config import DEFAULT_ISOLATION_GAP
from input.input_loader import load_details
from input.validator_input import prepare
from optimizer import run_optimizer
from output.exporter import write_output_csv
from output.metrics import (
    compare_results,
    format_comparison_table,
    format_single_result_summary,
)
from tests.test_participant3 import generate_invalid_placement_scenario
from validation.validator import validate_placement


def _detect_has_header(path: Path) -> bool:
    with path.open(mode="r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            first_col = stripped.split(",")[0].strip().lower()
            return first_col in {"part", "part_name", "name", "id", "part name"}
    return False


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 84)
    print("HEAT TREATMENT FURNACE TRAY PACKING OPTIMIZATION PIPELINE")
    print("=" * 84)

    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/sample_orders.csv")
    if not csv_path.exists():
        raise FileNotFoundError(f"Input orders CSV file not found: {csv_path}")

    has_header = _detect_has_header(csv_path)
    print(f"\n[1] Loading orders from CSV: {csv_path} (has_header={has_header})")

    details = load_details(csv_path, has_header=has_header)
    print(f"    Loaded order units: {len(details)} pcs")

    grouped_details = prepare(details, strategy="area_desc")
    shifts_summary = ", ".join(f"{k}: {len(v)}" for k, v in grouped_details.items())
    print(f"    Shift groups prepared: {shifts_summary}")

    print("\n[2] Running Participant 2 Optimizer (3D)...")
    opt_result, parts = run_optimizer(grouped_details)
    print(f"    Optimization completed: {len(opt_result.trays)} trays generated for {len(parts)} parts")

    print("\n[3] Running Participant 3 Baseline Shelf First-Fit (2D)...")
    baseline_result = run_baseline(
        parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
        allow_3d_rotation=False,
        sort_decreasing=False,
        algorithm_name="Baseline Shelf First-Fit (2D)",
    )
    print(f"    Baseline completed: {len(baseline_result.trays)} trays generated")

    print("\n[4] Validating placement results:")
    opt_report = validate_placement(
        opt_result,
        original_parts=parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    print(f"--- Participant 2 Optimizer Validation ---")
    print(opt_report.summary())

    baseline_report = validate_placement(
        baseline_result,
        original_parts=parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    print(f"\n--- Participant 3 Baseline Validation ---")
    print(baseline_report.summary())

    print("\n[5] Detailed tray summary (Participant 2 Optimizer):")
    print(format_single_result_summary(opt_result, original_parts=parts))

    print("\n[6] Comparing Baseline vs Participant 2 Optimizer:")
    comparison_report = compare_results(baseline_result, opt_result, original_parts=parts)
    print(format_comparison_table(comparison_report))

    baseline_csv = "output_baseline.csv"
    opt_csv = "output_optimized.csv"
    write_output_csv(baseline_csv, baseline_result)
    write_output_csv(opt_csv, opt_result)
    print(f"\n[7] Exporting placements to CSV:")
    print(f"    Baseline placement saved to: {baseline_csv}")
    print(f"    Optimized placement saved to: {opt_csv}")

    print("\n[8] Self-testing validator error detection on invalid placement scenario:")
    broken_result, broken_parts = generate_invalid_placement_scenario()
    broken_report = validate_placement(
        broken_result,
        original_parts=broken_parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    print(broken_report.summary())


if __name__ == "__main__":
    main()
