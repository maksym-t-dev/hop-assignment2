"""
Модуль экспорта результатов раскладки деталей на противнях в CSV-файл (Задача 3).
Ответственность: Участник №3.
"""

from __future__ import annotations

from pathlib import Path

from common.models import PlacementResult


CSV_HEADERS = [
    "tray_id",
    "order_date",
    "half_day",
    "part_id",
    "part_name",
    "x_cm",
    "y_cm",
    "placed_width_cm",
    "placed_length_cm",
    "x_max_cm",
    "y_max_cm",
    "orientation",
    "weight_kg",
]


def write_output_csv(filename: str | Path, result: PlacementResult) -> bool:
    """
    Сохраняет координаты, выбранную ориентацию и номер противня для каждой размещенной детали
    из `result` в выходной CSV-файл `filename` (Задача 3).
    Возвращает `True` при успешном сохранении.
    """
    # TODO: Участник №3 — Реализовать экспорт размещенных деталей в CSV-файл по колонкам CSV_HEADERS
    _ = (filename, result)
    return False
