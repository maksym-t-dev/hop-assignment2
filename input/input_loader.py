"""
Чтение входного CSV-файла с заказами, разворачивание количества деталей и группировка по времени.
Ответственность: Участник №1.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common.models import Part


def load_orders_from_csv(filepath: str | Path) -> list[dict[str, Any]]:
    """
    Читает входной CSV-файл с заказами на термообработку.

    Ожидаемые колонки CSV:
    - `order_id` / `part_id`
    - `name` (название детали)
    - `length_cm`, `width_cm`, `height_cm` (габариты 3D-детали, см)
    - `weight_kg` (вес одной штуки, кг)
    - `quantity` (количество штук в заказе)
    - `order_datetime` или `order_date` + `order_time` (дата и время заказа)
    """
    # TODO: Участник №1 — Реализовать чтение CSV, валидацию строк через validate_order_row и парсинг типов
    _ = filepath
    return []


def expand_orders_to_parts(raw_orders: list[dict[str, Any]]) -> list[Part]:
    """
    Разворачивает заказы с количеством `quantity > 1` в список индивидуальных деталей `Part`
    (например, заказ `A` с количеством 3 превращается в `A_1`, `A_2`, `A_3`)
    и определяет половину дня `half_day`:
    - `1` для заказов с 00:00 до 11:59 (первая половина дня);
    - `2` для заказов с 12:00 до 23:59 (вторая половина дня).
    """
    # TODO: Участник №1 — Реализовать разворачивание количества (A -> A_1, A_2...) и создание объектов Part
    _ = raw_orders
    return []


def group_parts_by_time_window(parts: list[Part]) -> dict[tuple[str, int], list[Part]]:
    """
    Группирует список деталей `Part` по ключу `(order_date, half_day)`.
    Детали из разных временных групп не могут находиться на одном противне.
    """
    # TODO: Участник №1 — Сгруппировать детали по (order_date, half_day) и отсортировать в хронологическом порядке
    _ = parts
    return {}
