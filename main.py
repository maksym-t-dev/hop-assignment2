"""
Главная точка входа проекта (соединяет модули Участников №1, №2 и №3).

Пайплайн выполнения:
1. [Участник №1] Чтение входного CSV (`input/input_loader.py`) и фильтрация (`input/validator_input.py`).
2. [Участник №3] Запуск базового алгоритма `run_baseline` (`baseline/baseline.py`).
3. [Участник №2] Запуск оптимизированного алгоритма `run_optimizer` (`optimizer/optimizer.py`).
4. [Участник №3] Проверка обоих результатов через `validate_placement` (`validation/validator.py`).
5. [Участник №3] Сравнение метрик `compare_results` и экспорт в CSV (`output/metrics.py`, `output/exporter.py`).
"""

from __future__ import annotations

from pathlib import Path
import sys

from baseline.baseline import run_baseline
from common.config import DEFAULT_ISOLATION_GAP
from input.input_loader import expand_orders_to_parts, load_orders_from_csv
from optimizer.optimizer import run_optimizer
from output.exporter import write_output_csv
from output.metrics import compare_results, format_comparison_table
from validation.validator import validate_placement


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    input_csv = Path("tests/test_data.csv")
    print("=" * 80)
    print("ПРОЕКТ ОПТИМИЗАЦИИ ЗАГРУЗКИ ПЕЧИ ТЕРМООБРАБОТКИ (ТРИ УЧАСТНИКА)")
    print("=" * 80)

    # Шаг 1 (Участник №1): Загрузка и подготовка входных данных
    raw_orders = load_orders_from_csv(input_csv)
    parts = expand_orders_to_parts(raw_orders)
    print(f"[Участник №1] Загружено заказов из {input_csv}: {len(raw_orders)}, развернуто деталей: {len(parts)}")

    # Шаг 2 (Участник №3): Базовый алгоритм размещения (Baseline)
    baseline_result = run_baseline(parts, isolation_gap=DEFAULT_ISOLATION_GAP)
    baseline_report = validate_placement(baseline_result, original_parts=parts, isolation_gap=DEFAULT_ISOLATION_GAP)
    print(f"[Участник №3] Baseline: противней={len(baseline_result.trays)} | {baseline_report.summary()}")

    # Шаг 3 (Участник №2): Оптимизированный алгоритм размещения (Optimizer)
    optimized_result = run_optimizer(parts, isolation_gap=DEFAULT_ISOLATION_GAP)
    optimized_report = validate_placement(optimized_result, original_parts=parts, isolation_gap=DEFAULT_ISOLATION_GAP)
    print(f"[Участник №2] Optimizer: противней={len(optimized_result.trays)} | {optimized_report.summary()}")

    # Шаг 4 (Участник №3): Сравнение эффективности и экспорт результатов в CSV
    comparison = compare_results(
        baseline_result,
        optimized_result,
        original_parts=parts,
        isolation_gap=DEFAULT_ISOLATION_GAP,
    )
    print("\n" + format_comparison_table(comparison))

    out_csv = Path("output_optimized.csv")
    exported = write_output_csv(out_csv, optimized_result)
    print(f"\n[Участник №3] Экспорт в {out_csv}: {'выполнен' if exported else 'TODO (еще не реализован)'}")


if __name__ == "__main__":
    main()
