"""Общие модели данных (Data Contract) между Участниками №1, №2 и №3."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from common.config import FLOAT_TOLERANCE, MAX_TRAY_WEIGHT, TRAY_LENGTH, TRAY_WIDTH


class Rotation(Enum):
    """Угол поворота детали на плоскости противня."""

    DEG_0 = 0
    DEG_90 = 90


class Face(Enum):
    """Грань 3D-детали, которой она укладывается на поверхность противня."""

    L_W = "L-W"  # Length x Width
    L_H = "L-H"  # Length x Height
    W_H = "W-H"  # Width x Height


@dataclass(frozen=True)
class Part:
    """Модель единичной 3D-детали, готовой к размещению на противне."""

    id: str
    name: str
    length: float
    width: float
    height: float
    weight: float
    order_date: str  # Формат YYYY-MM-DD
    half_day: int    # 1 (00:00–11:59) или 2 (12:00–23:59)

    @property
    def group_key(self) -> tuple[str, int]:
        """Ключ временной группы (дата заказа + половина дня)."""
        return (self.order_date, self.half_day)

    def get_valid_base_dimensions(
        self,
        allow_3d_rotation: bool = True,
    ) -> list[tuple[float, float, str]]:
        """
        Возвращает допустимые варианты габаритов основания (width, length, label)
        при укладке 3D-детали любой из 3 граней (L-W, L-H, W-H) и повороте на 0° или 90°.
        """
        if allow_3d_rotation:
            raw_options = [
                (self.width, self.length, f"{Face.L_W.value} (0°)"),
                (self.length, self.width, f"{Face.L_W.value} (90°)"),
                (self.height, self.length, f"{Face.L_H.value} (0°)"),
                (self.length, self.height, f"{Face.L_H.value} (90°)"),
                (self.height, self.width, f"{Face.W_H.value} (0°)"),
                (self.width, self.height, f"{Face.W_H.value} (90°)"),
            ]
        else:
            raw_options = [
                (self.width, self.length, f"{Face.L_W.value} (0°)"),
                (self.length, self.width, f"{Face.L_W.value} (90°)"),
            ]

        unique_options: list[tuple[float, float, str]] = []
        seen_dims: list[tuple[float, float]] = []

        for w, l, label in raw_options:
            if not any(
                abs(w - sw) <= FLOAT_TOLERANCE and abs(l - sl) <= FLOAT_TOLERANCE
                for sw, sl in seen_dims
            ):
                seen_dims.append((w, l))
                unique_options.append((w, l, label))

        return unique_options

    def is_valid_footprint(self, placed_width: float, placed_length: float) -> bool:
        """Проверяет, соответствуют ли переданные габариты одной из 3D-граней детали."""
        return any(
            abs(placed_width - w) <= FLOAT_TOLERANCE
            and abs(placed_length - l) <= FLOAT_TOLERANCE
            for w, l, _ in self.get_valid_base_dimensions(allow_3d_rotation=True)
        )


@dataclass
class Placement:
    """Размещение конкретной детали на противне."""

    part: Part
    tray_id: int
    x: float
    y: float
    placed_width: float
    placed_length: float
    orientation_label: str = "L-W (0°)"

    @property
    def x_max(self) -> float:
        """Правая координата детали по оси X."""
        return self.x + self.placed_width

    @property
    def y_max(self) -> float:
        """Верхняя координата детали по оси Y."""
        return self.y + self.placed_length

    @property
    def area(self) -> float:
        """Площадь основания размещенной детали, см²."""
        return self.placed_width * self.placed_length


@dataclass
class Tray:
    """Модель сетчатого противня печи со списком размещенных деталей."""

    id: int
    group_key: tuple[str, int]
    placements: list[Placement] = field(default_factory=list)
    max_width: float = TRAY_WIDTH
    max_length: float = TRAY_LENGTH
    max_weight: float = MAX_TRAY_WEIGHT

    @property
    def total_weight(self) -> float:
        """Суммарный вес всех деталей на противне, кг."""
        return sum(p.part.weight for p in self.placements)

    @property
    def total_parts_area(self) -> float:
        """Суммарная площадь оснований всех деталей на противне, см²."""
        return sum(p.area for p in self.placements)

    @property
    def area_utilization_pct(self) -> float:
        """Коэффициент полезного использования площади противня, %."""
        tray_area = self.max_width * self.max_length
        return (self.total_parts_area / tray_area * 100.0) if tray_area > 0 else 0.0

    @property
    def weight_utilization_pct(self) -> float:
        """Коэффициент использования грузоподъемности противня, %."""
        return (self.total_weight / self.max_weight * 100.0) if self.max_weight > 0 else 0.0


@dataclass
class PlacementResult:
    """Итоговый результат работы алгоритма укладки (Baseline или Optimizer)."""

    algorithm_name: str
    trays: list[Tray] = field(default_factory=list)
    unplaced_parts: list[Part] = field(default_factory=list)
    execution_time_sec: float = 0.0


@dataclass
class ValidationError:
    """Описание одной обнаруженной ошибки валидации."""

    code: str
    message: str
    tray_id: int | None = None
    part_ids: list[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    """Отчет о проверке корректности размещения деталей."""

    is_valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    checked_trays_count: int = 0
    checked_parts_count: int = 0

    def summary(self) -> str:
        """Формирует текстовую сводку о результатах валидации."""
        status = "VALID" if self.is_valid else "INVALID"
        lines = [
            f"Validation status: {status} "
            f"(trays={self.checked_trays_count}, parts={self.checked_parts_count}, errors={len(self.errors)})"
        ]
        for err in self.errors:
            lines.append(f"  - [{err.code}] tray={err.tray_id} parts={err.part_ids}: {err.message}")
        return "\n".join(lines)
