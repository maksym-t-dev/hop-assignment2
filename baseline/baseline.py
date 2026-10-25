"""
Базовый алгоритм размещения (Обычный способ / Shelf First-Fit) для сравнения с оптимизатором (Задача 2).
Ответственность: Участник №3.
"""

from __future__ import annotations

import time

from common.config import DEFAULT_ISOLATION_GAP
from common.models import Part, PlacementResult, Tray


def _pack_group_shelf_first_fit(
    group_key: tuple[str, int],
    group_parts: list[Part],
    start_tray_id: int,
    isolation_gap: float,
) -> tuple[list[Tray], list[Part]]:
    """
    Последовательно укладывает детали одной временной группы `group_parts`
    в порядке их поступления простым полочным методом (слева направо, снизу вверх)
    без сложной оптимизации раскроя и без перебора 3D-граней.
    """
    # TODO: Участник №3 — Реализовать простую последовательную полочную укладку деталей группы
    _ = (group_key, start_tray_id, isolation_gap)
    return [], list(group_parts)


def run_baseline(
    parts: list[Part],
    isolation_gap: float = DEFAULT_ISOLATION_GAP,
) -> PlacementResult:
    """
    Запускает базовый алгоритм размещения («Обычный способ») для всех входных деталей (Задача 2).
    """
    start_time = time.perf_counter()

    # TODO: Участник №3 — Сгруппировать детали по (order_date, half_day) и вызвать _pack_group_shelf_first_fit
    _ = (parts, isolation_gap)
    trays: list[Tray] = []
    unplaced_parts: list[Part] = []

    elapsed = time.perf_counter() - start_time
    return PlacementResult(
        algorithm_name="Baseline (Shelf First-Fit)",
        trays=trays,
        unplaced_parts=unplaced_parts,
        execution_time_sec=elapsed,
    )
