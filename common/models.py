from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from math import isfinite

from common.config import FLOAT_TOLERANCE, MAX_TRAY_WEIGHT, TRAY_LENGTH, TRAY_WIDTH


class Rotation(Enum):
    DEG_0 = 0
    DEG_90 = 90


class Face(Enum):
    L_W = "L-W"
    L_H = "L-H"
    W_H = "W-H"


@dataclass(frozen=True)
class Part:
    id: str
    name: str
    length: float
    width: float
    height: float
    weight: float
    order_date: str
    half_day: int
    order_time_str: str = ""
    order_time: datetime | None = None

    def __post_init__(self) -> None:
        if not all(isfinite(value) and value > 0 for value in (
            self.length, self.width, self.height, self.weight
        )):
            raise ValueError("Part dimensions and weight must be finite and positive")
        if self.half_day not in (1, 2):
            raise ValueError("half_day must be 1 or 2")
        if not self.order_time_str and self.order_time is not None:
            object.__setattr__(
                self,
                "order_time_str",
                self.order_time.strftime("%Y-%m-%d %H:%M:%S"),
            )
        elif self.order_time_str and self.order_time is None:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
                try:
                    dt = datetime.strptime(self.order_time_str, fmt)
                    object.__setattr__(self, "order_time", dt)
                    break
                except ValueError:
                    pass

        if not self.order_time_str and "@" in self.id and "#" in self.id:
            try:
                candidate = self.id.split("@", 1)[1].rsplit("#", 1)[0]
                dt = datetime.strptime(candidate, "%Y-%m-%d %H:%M:%S")
                object.__setattr__(self, "order_time_str", candidate)
                if self.order_time is None:
                    object.__setattr__(self, "order_time", dt)
            except ValueError:
                pass

        if not self.order_time_str and self.order_date:
            hour = 8 if self.half_day == 1 else 14
            candidate = f"{self.order_date} {hour:02d}:00:00"
            object.__setattr__(self, "order_time_str", candidate)
            if self.order_time is None:
                try:
                    dt = datetime.strptime(candidate, "%Y-%m-%d %H:%M:%S")
                    object.__setattr__(self, "order_time", dt)
                except ValueError:
                    pass

    @property
    def group_key(self) -> tuple[str, int]:
        return (self.order_date, self.half_day)

    @property
    def group_label(self) -> str:
        period = "AM (00:00-11:59)" if self.half_day == 1 else "PM (12:00-23:59)"
        return f"{self.order_date} [{period}]"

    def get_valid_base_dimensions(
        self,
        allow_3d_rotation: bool = True,
    ) -> list[tuple[float, float, str]]:
        if allow_3d_rotation:
            raw_options = [
                (self.width, self.length, f"{Face.L_W.value} (0 deg)"),
                (self.length, self.width, f"{Face.L_W.value} (90 deg)"),
                (self.height, self.length, f"{Face.L_H.value} (0 deg)"),
                (self.length, self.height, f"{Face.L_H.value} (90 deg)"),
                (self.height, self.width, f"{Face.W_H.value} (0 deg)"),
                (self.width, self.height, f"{Face.W_H.value} (90 deg)"),
            ]
        else:
            raw_options = [
                (self.width, self.length, f"{Face.L_W.value} (0 deg)"),
                (self.length, self.width, f"{Face.L_W.value} (90 deg)"),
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
        return any(
            abs(placed_width - w) <= FLOAT_TOLERANCE
            and abs(placed_length - l) <= FLOAT_TOLERANCE
            for w, l, _ in self.get_valid_base_dimensions(allow_3d_rotation=True)
        )


@dataclass
class Placement:
    part: Part
    tray_id: int
    x: float
    y: float
    placed_width: float
    placed_length: float
    orientation_label: str = "L-W (0 deg)"
    shift_tray_id: int = 0

    def __post_init__(self) -> None:
        if self.shift_tray_id == 0:
            self.shift_tray_id = self.tray_id

    @property
    def x_max(self) -> float:
        return self.x + self.placed_width

    @property
    def y_max(self) -> float:
        return self.y + self.placed_length

    @property
    def area(self) -> float:
        return self.placed_width * self.placed_length


@dataclass
class Tray:
    id: int
    group_key: tuple[str, int]
    placements: list[Placement] = field(default_factory=list)
    max_width: float = TRAY_WIDTH
    max_length: float = TRAY_LENGTH
    max_weight: float = MAX_TRAY_WEIGHT
    shift_tray_id: int = 0

    def __post_init__(self) -> None:
        if self.shift_tray_id == 0:
            self.shift_tray_id = self.id

    @property
    def total_weight(self) -> float:
        return sum(p.part.weight for p in self.placements)

    @property
    def total_parts_area(self) -> float:
        return sum(p.area for p in self.placements)

    @property
    def tray_area(self) -> float:
        return self.max_width * self.max_length

    @property
    def area_utilization_pct(self) -> float:
        return (self.total_parts_area / self.tray_area * 100.0) if self.tray_area > 0 else 0.0

    @property
    def weight_utilization_pct(self) -> float:
        return (self.total_weight / self.max_weight * 100.0) if self.max_weight > 0 else 0.0


@dataclass
class PlacementResult:
    algorithm_name: str
    trays: list[Tray] = field(default_factory=list)
    unplaced_parts: list[Part] = field(default_factory=list)
    execution_time_sec: float = 0.0

    @property
    def total_trays(self) -> int:
        return len(self.trays)

    @property
    def total_placed_parts(self) -> int:
        return sum(len(t.placements) for t in self.trays)


@dataclass
class ValidationError:
    code: str
    message: str
    tray_id: int | None = None
    part_ids: list[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    is_valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    checked_trays_count: int = 0
    checked_parts_count: int = 0

    def summary(self) -> str:
        status = "VALIDATION SUCCESS (VALID)" if self.is_valid else "VALIDATION FAILED (INVALID)"
        lines = [
            f"=== Validation Report: {status} ===",
            f"Checked Trays: {self.checked_trays_count} | Checked Parts: {self.checked_parts_count}",
        ]
        if self.is_valid:
            lines.append(
                "All constraints (500x500 cm bounds, isolation gaps, weight <= 200 kg, time windows) are satisfied."
            )
        else:
            lines.append(f"Constraint violations found: {len(self.errors)}")
            for idx, err in enumerate(self.errors, start=1):
                tray_info = f" [Tray #{err.tray_id}]" if err.tray_id is not None else ""
                parts_info = f" (Parts: {', '.join(err.part_ids)})" if err.part_ids else ""
                lines.append(f"  {idx}. [{err.code}]{tray_info}{parts_info}: {err.message}")
        return "\n".join(lines)

    def format_report(self) -> str:
        return self.summary()
