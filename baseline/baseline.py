from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
import time

from common.config import (
    DEFAULT_ISOLATION_GAP,
    EDGE_ISOLATION_MARGIN,
    FLOAT_TOLERANCE,
    MAX_TRAY_WEIGHT,
    PART_ISOLATION_GAP,
    TRAY_LENGTH,
    TRAY_WIDTH,
    USABLE_TRAY_LENGTH,
    USABLE_TRAY_WIDTH,
)
from common.models import Part, Placement, PlacementResult, Tray


@dataclass
class _Shelf:
    y: float
    height: float
    current_x: float = EDGE_ISOLATION_MARGIN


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
        isolation_gap: float = PART_ISOLATION_GAP,
        edge_margin: float = EDGE_ISOLATION_MARGIN,
    ) -> bool:
        if self.tray.total_weight + part.weight > self.tray.max_weight + FLOAT_TOLERANCE:
            return False

        max_usable_w = self.tray.max_width - edge_margin
        max_usable_l = self.tray.max_length - edge_margin

        if (
            edge_margin + placed_w > max_usable_w + FLOAT_TOLERANCE
            or edge_margin + placed_l > max_usable_l + FLOAT_TOLERANCE
        ):
            return False

        for shelf in self.shelves:
            x_pos = shelf.current_x + isolation_gap
            if (
                x_pos + placed_w <= max_usable_w + FLOAT_TOLERANCE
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
                        shift_tray_id=self.tray.shift_tray_id,
                    )
                )
                shelf.current_x = round(x_pos + placed_w, 4)
                return True

        if not self.shelves:
            new_y = edge_margin
        else:
            last_shelf = self.shelves[-1]
            new_y = round(last_shelf.y + last_shelf.height + isolation_gap, 4)

        if (
            new_y + placed_l <= max_usable_l + FLOAT_TOLERANCE
            and edge_margin + placed_w <= max_usable_w + FLOAT_TOLERANCE
        ):
            new_shelf = _Shelf(
                y=new_y,
                height=placed_l,
                current_x=round(edge_margin + placed_w, 4),
            )
            self.shelves.append(new_shelf)
            self.tray.placements.append(
                Placement(
                    part=part,
                    tray_id=self.tray.id,
                    x=round(edge_margin, 4),
                    y=round(new_y, 4),
                    placed_width=placed_w,
                    placed_length=placed_l,
                    orientation_label=orientation_label,
                    shift_tray_id=self.tray.shift_tray_id,
                )
            )
            return True

        return False


def _group_parts_by_time_window(parts: list[Part]) -> dict[tuple[str, int], list[Part]]:
    grouped: dict[tuple[str, int], list[Part]] = defaultdict(list)
    for part in parts:
        grouped[part.group_key].append(part)
    return dict(grouped)


def _pack_shift_group(
    group_key: tuple[str, int],
    group_parts: list[Part],
    isolation_gap: float = PART_ISOLATION_GAP,
    edge_margin: float = EDGE_ISOLATION_MARGIN,
    allow_3d_rotation: bool = False,
    sort_decreasing: bool = False,
) -> tuple[list[Tray], list[Part]]:
    if sort_decreasing:
        ordered_parts = sorted(
            group_parts,
            key=lambda p: (
                min(w * l for w, l, _ in p.get_valid_base_dimensions(allow_3d_rotation=allow_3d_rotation)),
                p.weight,
            ),
            reverse=True,
        )
    else:
        ordered_parts = sorted(
            group_parts,
            key=lambda p: (
                p.order_time or datetime.min,
                p.name,
                p.id,
            ),
        )

    trays: list[Tray] = []
    unplaced: list[Part] = []
    shift_tray_id = 1
    current_state: _ShelfTrayState | None = None

    for part in ordered_parts:
        if part.weight > MAX_TRAY_WEIGHT + FLOAT_TOLERANCE:
            unplaced.append(part)
            continue

        candidates = part.get_valid_base_dimensions(allow_3d_rotation=allow_3d_rotation)
        if allow_3d_rotation:
            candidates = sorted(candidates, key=lambda item: (item[0] * item[1], min(item[0], item[1])))

        placed = False
        if current_state is not None:
            for w, l, label in candidates:
                if current_state.try_place_part(
                    part=part,
                    placed_w=w,
                    placed_l=l,
                    orientation_label=label,
                    isolation_gap=isolation_gap,
                    edge_margin=edge_margin,
                ):
                    placed = True
                    break

        if not placed:
            new_tray = Tray(
                id=shift_tray_id,
                group_key=group_key,
                max_width=TRAY_WIDTH,
                max_length=TRAY_LENGTH,
                max_weight=MAX_TRAY_WEIGHT,
                shift_tray_id=shift_tray_id,
            )
            new_state = _ShelfTrayState(tray=new_tray)

            for w, l, label in candidates:
                if new_state.try_place_part(
                    part=part,
                    placed_w=w,
                    placed_l=l,
                    orientation_label=label,
                    isolation_gap=isolation_gap,
                    edge_margin=edge_margin,
                ):
                    placed = True
                    break

            if placed:
                trays.append(new_tray)
                shift_tray_id += 1
                current_state = new_state
            else:
                unplaced.append(part)
                current_state = None

    return trays, unplaced


def run_baseline(
    parts: list[Part],
    isolation_gap: float = PART_ISOLATION_GAP,
    edge_margin: float = EDGE_ISOLATION_MARGIN,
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

    for group_key in sorted(grouped.keys()):
        group_trays, group_unplaced = _pack_shift_group(
            group_key=group_key,
            group_parts=grouped[group_key],
            isolation_gap=isolation_gap,
            edge_margin=edge_margin,
            allow_3d_rotation=allow_3d_rotation,
            sort_decreasing=sort_decreasing,
        )
        all_trays.extend(group_trays)
        all_unplaced.extend(group_unplaced)

    elapsed = time.perf_counter() - start_time
    return PlacementResult(
        algorithm_name=algorithm_name,
        trays=all_trays,
        unplaced_parts=all_unplaced,
        execution_time_sec=elapsed,
    )
