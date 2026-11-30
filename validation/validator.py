from __future__ import annotations

from math import isfinite

from common.config import (
    DEFAULT_ISOLATION_GAP,
    EDGE_ISOLATION_MARGIN,
    FLOAT_TOLERANCE,
    MAX_TRAY_WEIGHT,
    PART_ISOLATION_GAP,
    TRAY_LENGTH,
    TRAY_WIDTH,
)
from common.models import (
    Part,
    Placement,
    PlacementResult,
    Tray,
    ValidationError,
    ValidationReport,
)


def _intervals_distance(a_min: float, a_max: float, b_min: float, b_max: float) -> float:
    if a_max < b_min:
        return b_min - a_max
    if b_max < a_min:
        return a_min - b_max
    return -min(a_max - b_min, b_max - a_min)


def _check_bounds(
    tray: Tray,
    errors: list[ValidationError],
    edge_margin: float = EDGE_ISOLATION_MARGIN,
) -> None:
    max_w = tray.max_width if tray.max_width > 0 else TRAY_WIDTH
    max_l = tray.max_length if tray.max_length > 0 else TRAY_LENGTH
    min_x = edge_margin
    min_y = edge_margin
    max_x = max_w - edge_margin
    max_y = max_l - edge_margin

    for placement in tray.placements:
        part = placement.part
        if (
            placement.x < min_x - FLOAT_TOLERANCE
            or placement.y < min_y - FLOAT_TOLERANCE
            or placement.x_max > max_x + FLOAT_TOLERANCE
            or placement.y_max > max_y + FLOAT_TOLERANCE
        ):
            errors.append(
                ValidationError(
                    code="OUT_OF_BOUNDS",
                    message=(
                        f"Part {part.id} violates edge bounds "
                        f"[{min_x:.1f}..{max_x:.1f}, {min_y:.1f}..{max_y:.1f} cm]: "
                        f"X=[{placement.x:.1f}..{placement.x_max:.1f}], "
                        f"Y=[{placement.y:.1f}..{placement.y_max:.1f}]"
                    ),
                    tray_id=tray.id,
                    part_ids=[part.id],
                )
            )


def _check_weight_limit(tray: Tray, errors: list[ValidationError]) -> None:
    max_weight = tray.max_weight if tray.max_weight > 0 else MAX_TRAY_WEIGHT
    if tray.total_weight > max_weight + FLOAT_TOLERANCE:
        errors.append(
            ValidationError(
                code="WEIGHT_LIMIT_EXCEEDED",
                message=(
                    f"Tray weight limit exceeded: {tray.total_weight:.2f} kg > "
                    f"allowed {max_weight:.2f} kg"
                ),
                tray_id=tray.id,
                part_ids=[p.part.id for p in tray.placements],
            )
        )


def _check_overlaps_and_isolation(
    tray: Tray,
    isolation_gap: float,
    errors: list[ValidationError],
) -> None:
    placements: list[Placement] = tray.placements
    for idx, p1 in enumerate(placements):
        for p2 in placements[idx + 1 :]:
            dx = _intervals_distance(p1.x, p1.x_max, p2.x, p2.x_max)
            dy = _intervals_distance(p1.y, p1.y_max, p2.y, p2.y_max)

            if dx < -FLOAT_TOLERANCE and dy < -FLOAT_TOLERANCE:
                errors.append(
                    ValidationError(
                        code="OVERLAP",
                        message=(
                            f"Parts {p1.part.id} and {p2.part.id} overlap: "
                            f"[{p1.x:.1f}..{p1.x_max:.1f}, {p1.y:.1f}..{p1.y_max:.1f}] and "
                            f"[{p2.x:.1f}..{p2.x_max:.1f}, {p2.y:.1f}..{p2.y_max:.1f}]"
                        ),
                        tray_id=tray.id,
                        part_ids=[p1.part.id, p2.part.id],
                    )
                )
                continue

            separation = max(dx, dy)
            if separation + FLOAT_TOLERANCE < isolation_gap:
                errors.append(
                    ValidationError(
                        code="ISOLATION_GAP_VIOLATION",
                        message=(
                            f"Isolation gap violation ({isolation_gap:.1f} cm) between "
                            f"{p1.part.id} and {p2.part.id}: actual gap {max(0.0, separation):.2f} cm"
                        ),
                        tray_id=tray.id,
                        part_ids=[p1.part.id, p2.part.id],
                    )
                )


def _check_group_consistency(tray: Tray, errors: list[ValidationError]) -> None:
    for placement in tray.placements:
        part = placement.part
        if part.group_key != tray.group_key:
            errors.append(
                ValidationError(
                    code="GROUP_MISMATCH",
                    message=(
                        f"Part {part.id} from time group {part.group_key} is placed "
                        f"on tray with group {tray.group_key}"
                    ),
                    tray_id=tray.id,
                    part_ids=[part.id],
                )
            )


def _check_orientations(tray: Tray, errors: list[ValidationError]) -> None:
    for placement in tray.placements:
        part = placement.part
        if not part.is_valid_footprint(placement.placed_width, placement.placed_length):
            errors.append(
                ValidationError(
                    code="INVALID_ORIENTATION",
                    message=(
                        f"Footprint dimensions {placement.placed_width:.1f}x{placement.placed_length:.1f} cm "
                        f"do not match any valid 3D face of part {part.id} "
                        f"({part.length:.1f}x{part.width:.1f}x{part.height:.1f} cm)"
                    ),
                    tray_id=tray.id,
                    part_ids=[part.id],
                )
            )


def _check_completeness(
    result: PlacementResult,
    original_parts: list[Part] | None,
    errors: list[ValidationError],
) -> None:
    placed_ids = [p.part.id for tray in result.trays for p in tray.placements]
    seen: set[str] = set()
    duplicates: set[str] = set()

    for pid in placed_ids:
        if pid in seen:
            duplicates.add(pid)
        seen.add(pid)

    if duplicates:
        errors.append(
            ValidationError(
                code="DUPLICATE_PLACEMENT",
                message=f"Parts placed more than once: {sorted(duplicates)}",
                part_ids=sorted(duplicates),
            )
        )

    if result.unplaced_parts:
        unplaced_ids = [p.id for p in result.unplaced_parts]
        errors.append(
            ValidationError(
                code="UNPLACED_PARTS",
                message=f"Unplaced parts detected ({len(unplaced_ids)} pcs): {unplaced_ids}",
                part_ids=unplaced_ids,
            )
        )

    if original_parts is not None:
        expected_ids = {p.id for p in original_parts}
        missing_ids = sorted(expected_ids - seen)
        extra_ids = sorted(seen - expected_ids)

        if missing_ids:
            errors.append(
                ValidationError(
                    code="MISSING_PARTS",
                    message=f"Input parts missing from placement: {missing_ids}",
                    part_ids=missing_ids,
                )
            )
        if extra_ids:
            errors.append(
                ValidationError(
                    code="UNKNOWN_PART",
                    message=f"Unknown parts not present in input: {extra_ids}",
                    part_ids=extra_ids,
                )
            )


def validate_placement(
    result: PlacementResult,
    original_parts: list[Part] | None = None,
    isolation_gap: float = PART_ISOLATION_GAP,
    edge_margin: float = EDGE_ISOLATION_MARGIN,
) -> ValidationReport:
    errors: list[ValidationError] = []
    placed_count = sum(len(tray.placements) for tray in result.trays)

    for tray in result.trays:
        invalid_geometry = any(
            not all(isfinite(v) for v in (p.x, p.y, p.placed_width, p.placed_length))
            or p.placed_width <= 0 or p.placed_length <= 0
            for p in tray.placements
        )
        if invalid_geometry:
            errors.append(ValidationError(
                code="INVALID_GEOMETRY", message="Nonfinite coordinates or invalid footprint",
                tray_id=tray.id,
            ))
            continue
        _check_bounds(tray, errors, edge_margin=edge_margin)
        _check_weight_limit(tray, errors)
        _check_overlaps_and_isolation(tray, isolation_gap, errors)
        _check_group_consistency(tray, errors)
        _check_orientations(tray, errors)

    _check_completeness(result, original_parts, errors)

    return ValidationReport(
        is_valid=len(errors) == 0,
        errors=errors,
        checked_trays_count=len(result.trays),
        checked_parts_count=placed_count,
    )
