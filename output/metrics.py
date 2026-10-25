"""
Модуль подсчета эффективности и сравнения «Обычного способа» (Baseline) и «Оптимизации» (Задача 4).
Ответственность: Участник №3.
"""

from __future__ import annotations

from dataclasses import dataclass

from common.config import DEFAULT_ISOLATION_GAP
from common.models import Part, PlacementResult


@dataclass
class AlgorithmMetrics:
    """Показатели эффективности одного запуска алгоритма раскладки."""

    algorithm_name: str
    total_trays: int = 0
    theoretical_min_trays: int = 0
    placed_parts_count: int = 0
    unplaced_parts_count: int = 0
    avg_area_utilization_pct: float = 0.0
    avg_weight_utilization_pct: float = 0.0
    constraint_violations_count: int = 0
    execution_time_ms: float = 0.0


@dataclass
class ComparisonReport:
    """Отчет сравнения базового (Baseline) и оптимизированного (Optimizer) алгоритмов."""

    baseline_metrics: AlgorithmMetrics
    optimized_metrics: AlgorithmMetrics
    trays_saved: int = 0
    tray_savings_pct: float = 0.0
    area_utilization_diff_pct: float = 0.0
    weight_utilization_diff_pct: float = 0.0


def compute_theoretical_lower_bound(parts: list[Part]) -> int:
    """
    Вычисляет теоретическую нижнюю границу числа противней (N_LB) с учетом
    временных групп, минимальной площади граней деталей и лимита веса 200 кг.
    """
    # TODO: Участник №3 — Реализовать расчет теоретического минимума противней N_LB
    _ = parts
    return 0


def calculate_metrics(
    result: PlacementResult,
    original_parts: list[Part] | None = None,
    isolation_gap: float = DEFAULT_ISOLATION_GAP,
) -> AlgorithmMetrics:
    """
    Рассчитывает метрики качества для одного `PlacementResult`:
    - количество противней;
    - средний % использования площади и веса;
    - количество нарушений ограничений (через вызов `validate_placement`).
    """
    # TODO: Участник №3 — Реализовать подсчет метрик эффективности и числа нарушений ограничений
    _ = isolation_gap
    return AlgorithmMetrics(
        algorithm_name=result.algorithm_name,
        total_trays=len(result.trays),
        theoretical_min_trays=compute_theoretical_lower_bound(original_parts or []),
        placed_parts_count=sum(len(t.placements) for t in result.trays),
        unplaced_parts_count=len(result.unplaced_parts),
        execution_time_ms=result.execution_time_sec * 1000.0,
    )


def compare_results(
    baseline_res: PlacementResult,
    optimized_res: PlacementResult,
    original_parts: list[Part] | None = None,
    isolation_gap: float = DEFAULT_ISOLATION_GAP,
) -> ComparisonReport:
    """
    Сравнивает «Обычный способ» (`baseline_res`) и «Оптимизацию» (`optimized_res`),
    вычисляя процент экономии противней:
        S = ((N_base - N_opt) / N_base) * 100%
    """
    # TODO: Участник №3 — Реализовать сравнение метрик и расчет экономии противней S%
    base_m = calculate_metrics(baseline_res, original_parts, isolation_gap)
    opt_m = calculate_metrics(optimized_res, original_parts, isolation_gap)
    return ComparisonReport(
        baseline_metrics=base_m,
        optimized_metrics=opt_m,
    )


def format_comparison_table(report: ComparisonReport) -> str:
    """
    Форматирует сравнительную таблицу показателей из Задачи 4:
    - Количество противней (шт.)
    - Экономия противней S (%)
    - Использование площади (%)
    - Использование веса (%)
    - Размещено деталей
    - Нарушения ограничений
    - Время работы (мс)
    """
    # TODO: Участник №3 — Реализовать табличное форматирование отчета сравнения
    b = report.baseline_metrics
    o = report.optimized_metrics
    return (
        f"[Comparison Skeleton] "
        f"{b.algorithm_name} (trays={b.total_trays}) vs "
        f"{o.algorithm_name} (trays={o.total_trays}) | "
        f"Savings: {report.tray_savings_pct:.2f}%"
    )
