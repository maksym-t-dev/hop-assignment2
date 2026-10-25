from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import time

from common.config import (
    DEFAULT_ISOLATION_GAP,
    FLOAT_TOLERANCE,
    MAX_TRAY_WEIGHT,
    TRAY_LENGTH,
    TRAY_WIDTH,
)
from common.models import Part, Placement, PlacementResult, Tray


@dataclass
class _Shelf:
    y: float
    height: float
    current_x: float = 0.0


@dataclass
class _ShelfTrayState:
    tray: Tray
    shelves: list[_Shelf] = field(default_factory=list)

    def try_place_part(
        self,
        part: Part,
        placed_w: float,
        placed_l: float,
        orientation_label: str,
        isolation_gap: float,
    ) -> bool:
        if self.tray.total_weight + part.weight > self.tray.max_weight + FLOAT_TOLERANCE:
            return False

        if (
            placed_w > self.tray.max_width + FLOAT_TOLERANCE
            or placed_l > self.tray.max_length + FLOAT_TOLERANCE
        ):
            return False

        for shelf in self.shelves:
            x_pos = shelf.current_x if shelf.current_x == 0.0 else shelf.current_x + isolation_gap
            if (
                x_pos + placed_w <= self.tray.max_width + FLOAT_TOLERANCE
                and placed_l <= shelf.height + FLOAT_TOLERANCE
            ):
                self.tray.placements.append(
                    Placement(
                        part=part,
                        tray_id=self.tray.id,
                        x=round(x_pos, 4),
                        y=round(shelf.y, 4),
                        placed_width=placed_w,
                        placed_length=placed_l,
                        orientation_label=orientation_label,
                    )
                )
                shelf.current_x = round(x_pos + placed_w, 4)
                return True

        if not self.shelves:
            new_y = 0.0
        else:
            last_shelf = self.shelves[-1]
            new_y = round(last_shelf.y + last_shelf.height + isolation_gap, 4)

        if new_y + placed_l <= self.tray.max_length + FLOAT_TOLERANCE:
            new_shelf = _Shelf(y=new_y, height=placed_l, current_x=placed_w)
            self.shelves.append(new_shelf)
            self.tray.placements.append(
                Placement(
                    part=part,
                    tray_id=self.tray.id,
                    x=0.0,
                    y=new_y,
                    placed_width=placed_w,
                    placed_length=placed_l,
                    orientation_label=orientation_label,
                )
            )
            return True

        return False


def _group_parts_by_time_window(parts: list[Part]) -> dict[tuple[str, int], list[Part]]:
    grouped: dict[tuple[str, int], list[Part]] = defaultdict(list)
    for part in parts:
        grouped[part.group_key].append(part)
    return dict(grouped)


def _pack_group_shelf_first_fit(
    group_key: tuple[str, int],
    group_parts: list[Part],
    start_tray_id: int,
    isolation_gap: float,
    allow_3d_rotation: bool = False,
    sort_decreasing: bool = False,
) -> tuple[list[Tray], list[Part]]:
    ordered_parts = list(group_parts)
    if sort_decreasing:
        ordered_parts.sort(
            key=lambda p: (
                min(w * l for w, l, _ in p.get_valid_base_dimensions(allow_3d_rotation=allow_3d_rotation)),
                p.weight,
            ),
            reverse=True,
        )

    tray_states: list[_ShelfTrayState] = []
    unplaced: list[Part] = []
    next_id = start_tray_id

    for part in ordered_parts:
        if part.weight > MAX_TRAY_WEIGHT + FLOAT_TOLERANCE:
            unplaced.append(part)
            continue

        candidates = part.get_valid_base_dimensions(allow_3d_rotation=allow_3d_rotation)
        if allow_3d_rotation:
            candidates = sorted(candidates, key=lambda item: (item[0] * item[1], min(item[0], item[1])))

        placed = False
        for state in tray_states:
            for w, l, label in candidates:
                if state.try_place_part(part, w, l, label, isolation_gap):
                    placed = True
                    break
            if placed:
                break

        if not placed:
            new_tray = Tray(
                id=next_id,
                group_key=group_key,
                max_width=TRAY_WIDTH,
                max_length=TRAY_LENGTH,
                max_weight=MAX_TRAY_WEIGHT,
            )
            next_id += 1
            new_state = _ShelfTrayState(tray=new_tray)

            for w, l, label in candidates:
                if new_state.try_place_part(part, w, l, label, isolation_gap):
                    placed = True
                    break

            if placed:
                tray_states.append(new_state)
            else:
                unplaced.append(part)

    return [state.tray for state in tray_states], unplaced


def run_baseline(
    parts: list[Part],
    isolation_gap: float = DEFAULT_ISOLATION_GAP,
    allow_3d_rotation: bool = False,
    sort_decreasing: bool = False,
    algorithm_name: str | None = None,
) -> PlacementResult:
    start_time = time.perf_counter()

    if algorithm_name is None:
        algorithm_name = (
            "Baseline Shelf First-Fit (3D)"
            if allow_3d_rotation
            else "Baseline Shelf First-Fit (2D)"
        )

    grouped = _group_parts_by_time_window(parts)
    all_trays: list[Tray] = []
    all_unplaced: list[Part] = []
    next_tray_id = 1

    for group_key in sorted(grouped.keys()):
        group_trays, group_unplaced = _pack_group_shelf_first_fit(
            group_key=group_key,
            group_parts=grouped[group_key],
            start_tray_id=next_tray_id,
            isolation_gap=isolation_gap,
            allow_3d_rotation=allow_3d_rotation,
            sort_decreasing=sort_decreasing,
        )
        all_trays.extend(group_trays)
        all_unplaced.extend(group_unplaced)
        next_tray_id += len(group_trays)

    elapsed = time.perf_counter() - start_time
    return PlacementResult(
        algorithm_name=algorithm_name,
        trays=all_trays,
        unplaced_parts=all_unplaced,
        execution_time_sec=elapsed,
    )
