"""
Первичная проверка и отсев некорректных входных заказов перед запуском укладки.
Ответственность: Участник №1.
"""

from __future__ import annotations

from typing import Any

from common.config import MAX_TRAY_WEIGHT, TRAY_LENGTH, TRAY_WIDTH


def can_fit_on_tray(
    length: float,
    width: float,
    height: float,
    tray_width: float = TRAY_WIDTH,
    tray_length: float = TRAY_LENGTH,
) -> bool:
    """
    Проверяет, может ли 3D-деталь хотя бы одной из своих граней (L-W, L-H, W-H)
    с учетом поворота на 0° или 90° поместиться на пустой противень `tray_width x tray_length`.
    """
    # TODO: Участник №1 — Проверить, существует ли хотя бы одна 3D-грань детали, помещающаяся в 500x500 см
    _ = (length, width, height, tray_width, tray_length)
    return True


def validate_order_row(row: dict[str, Any]) -> tuple[bool, str]:
    """
    Проверяет корректность одной строки входного заказа:
    1. Размеры `length`, `width`, `height` > 0.
    2. Вес одной детали `0 < weight <= MAX_TRAY_WEIGHT` (200 кг).
    3. Количество `quantity >= 1`.
    4. Деталь физически помещается на противень 500x500 см хотя бы одной гранью (`can_fit_on_tray`).
    5. Корректный формат даты и времени заказа.

    Возвращает `(True, "")` для валидной записи или `(False, "причина отклонения")`.
    """
    # TODO: Участник №1 — Реализовать отсев некорректных заказов (вес > 200 кг, размеры <= 0, габариты > 500 см)
    _ = (row, MAX_TRAY_WEIGHT)
    return True, ""
