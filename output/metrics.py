from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math

from common.config import DEFAULT_ISOLATION_GAP, MAX_TRAY_WEIGHT, TRAY_AREA
from common.models import Part, PlacementResult
from validation.validator import validate_placement


@dataclass
class AlgorithmMetrics:
    algorithm_name: str
    total_trays: int = 0
    theoretical_min_trays: int = 0
    placed_parts_count: int = 0
    unplaced_parts_count: int = 0
    avg_area_utilization_pct: float = 0.0
    avg_weight_utilization_pct: float = 0.0
    max_tray_weight_kg: float = 0.0
    constraint_violations_count: int = 0
    execution_time_ms: float = 0.0


@dataclass
class ComparisonReport:
    baseline_metrics: AlgorithmMetrics
    optimized_metrics: AlgorithmMetrics
    trays_saved: int = 0
    tray_savings_pct: float = 0.0
    area_utilization_diff_pct: float = 0.0
    weight_utilization_diff_pct: float = 0.0


def compute_theoretical_lower_bound(parts: list[Part]) -> int:
    if not parts:
        return 0

    grouped: dict[tuple[str, int], list[Part]] = defaultdict(list)
    for part in parts:
        grouped[part.group_key].append(part)

    total_lb = 0
    for group_parts in grouped.values():
        total_weight = sum(p.weight for p in group_parts)
        min_possible_area = sum(
            min(w * l for w, l, _ in p.get_valid_base_dimensions(allow_3d_rotation=True))
            for p in group_parts
        )
        lb_weight = math.ceil(total_weight / MAX_TRAY_WEIGHT)
        lb_area = math.ceil(min_possible_area / TRAY_AREA)
        total_lb += max(1, lb_weight, lb_area)

    return total_lb


def calculate_metrics(
    result: PlacementResult,
    original_parts: list[Part] | None = None,
    isolation_gap: float = DEFAULT_ISOLATION_GAP,
) -> AlgorithmMetrics:
    all_parts = (
        original_parts
        if original_parts is not None
        else [p.part for t in result.trays for p in t.placements] + result.unplaced_parts
    )
    n_lb = compute_theoretical_lower_bound(all_parts)
    validation_report = validate_placement(
        result,
        original_parts=original_parts,
        isolation_gap=isolation_gap,
    )

    if result.trays:
        avg_area = sum(t.area_utilization_pct for t in result.trays) / len(result.trays)
        avg_weight = sum(t.weight_utilization_pct for t in result.trays) / len(result.trays)
        max_weight = max(t.total_weight for t in result.trays)
    else:
        avg_area = 0.0
        avg_weight = 0.0
        max_weight = 0.0

    return AlgorithmMetrics(
        algorithm_name=result.algorithm_name,
        total_trays=len(result.trays),
        theoretical_min_trays=n_lb,
        placed_parts_count=sum(len(t.placements) for t in result.trays),
        unplaced_parts_count=len(result.unplaced_parts),
        avg_area_utilization_pct=avg_area,
        avg_weight_utilization_pct=avg_weight,
        max_tray_weight_kg=max_weight,
        constraint_violations_count=len(validation_report.errors),
        execution_time_ms=result.execution_time_sec * 1000.0,
    )


def format_single_result_summary(
    result: PlacementResult,
    original_parts: list[Part] | None = None,
    isolation_gap: float = DEFAULT_ISOLATION_GAP,
) -> str:
    m = calculate_metrics(result, original_parts=original_parts, isolation_gap=isolation_gap)
    lines = [
        f"=== Algorithm Metrics: {m.algorithm_name} ===",
        f"Total Trays (pcs)      : {m.total_trays} (Theoretical Min Trays N_LB = {m.theoretical_min_trays})",
        f"Parts Placed           : {m.placed_parts_count} (Unplaced: {m.unplaced_parts_count})",
        f"Surface Area Util (%)  : {m.avg_area_utilization_pct:.2f}%",
        f"Weight Util (%)        : {m.avg_weight_utilization_pct:.2f}% (Max Tray Weight: {m.max_tray_weight_kg:.2f} kg)",
        f"Constraint Violations  : {m.constraint_violations_count}",
        f"Execution Time (ms)    : {m.execution_time_ms:.2f} ms",
        "-" * 76,
        f"{'Tray':<10} | {'Time Window (Date, HD)':<22} | {'Parts':<8} | {'Weight (kg / %)':<16} | {'Area (%)':<11}",
        "-" * 76,
    ]
    for tray in result.trays:
        group_str = f"{tray.group_key[0]} (HD-{tray.group_key[1]})"
        weight_str = f"{tray.total_weight:6.1f} ({tray.weight_utilization_pct:5.1f}%)"
        area_str = f"{tray.area_utilization_pct:6.2f}%"
        lines.append(
            f"#{tray.id:<9} | {group_str:<22} | {len(tray.placements):<8} | {weight_str:<16} | {area_str:<11}"
        )
    lines.append("-" * 76)
    return "\n".join(lines)


def compare_results(
    baseline_res: PlacementResult,
    optimized_res: PlacementResult,
    original_parts: list[Part] | None = None,
    isolation_gap: float = DEFAULT_ISOLATION_GAP,
) -> ComparisonReport:
    base_m = calculate_metrics(baseline_res, original_parts=original_parts, isolation_gap=isolation_gap)
    opt_m = calculate_metrics(optimized_res, original_parts=original_parts, isolation_gap=isolation_gap)

    trays_saved = base_m.total_trays - opt_m.total_trays
    if base_m.total_trays > 0:
        savings_pct = (trays_saved / base_m.total_trays) * 100.0
    else:
        savings_pct = 0.0

    return ComparisonReport(
        baseline_metrics=base_m,
        optimized_metrics=opt_m,
        trays_saved=trays_saved,
        tray_savings_pct=savings_pct,
        area_utilization_diff_pct=opt_m.avg_area_utilization_pct - base_m.avg_area_utilization_pct,
        weight_utilization_diff_pct=opt_m.avg_weight_utilization_pct - base_m.avg_weight_utilization_pct,
    )


def format_comparison_table(report: ComparisonReport) -> str:
    b = report.baseline_metrics
    o = report.optimized_metrics

    b_total_parts = b.placed_parts_count + b.unplaced_parts_count
    o_total_parts = o.placed_parts_count + o.unplaced_parts_count
    b_parts_str = f"{b.placed_parts_count} / {b_total_parts}"
    o_parts_str = f"{o.placed_parts_count} / {o_total_parts}"
    parts_diff = o.placed_parts_count - b.placed_parts_count
    violations_diff = o.constraint_violations_count - b.constraint_violations_count

    lines = [
        "=== Algorithm Efficiency Comparison Table (Task 4) ===",
        f"Theoretical Min Trays N_LB: {b.theoretical_min_trays} trays",
        "=" * 84,
        f"{'Metric':<32} | {'Baseline':<18} | {'Optimized':<18} | {'Change':<10}",
        "-" * 84,
        f"{'Total Trays (pcs)':<32} | {b.total_trays:<18} | {o.total_trays:<18} | {-report.trays_saved:+d} pcs",
        f"{'Tray Savings S (%)':<32} | {'-':<18} | {f'{report.tray_savings_pct:.2f}%':<18} | {report.tray_savings_pct:+.2f}%",
        f"{'Surface Area Util (%)':<32} | {f'{b.avg_area_utilization_pct:.2f}%':<18} | {f'{o.avg_area_utilization_pct:.2f}%':<18} | {report.area_utilization_diff_pct:+.2f} pp",
        f"{'Weight Util (%)':<32} | {f'{b.avg_weight_utilization_pct:.2f}%':<18} | {f'{o.avg_weight_utilization_pct:.2f}%':<18} | {report.weight_utilization_diff_pct:+.2f} pp",
        f"{'Parts Placed':<32} | {b_parts_str:<18} | {o_parts_str:<18} | {parts_diff:+d} pcs",
        f"{'Constraint Violations':<32} | {b.constraint_violations_count:<18} | {o.constraint_violations_count:<18} | {violations_diff:+d}",
        f"{'Execution Time (ms)':<32} | {f'{b.execution_time_ms:.2f}':<18} | {f'{o.execution_time_ms:.2f}':<18} | {o.execution_time_ms - b.execution_time_ms:+.2f} ms",
        "=" * 84,
    ]
    return "\n".join(lines)
