"""Parsing input CSV with parts orders list."""
from __future__ import annotations

import csv
import math
import re
from datetime import datetime
from pathlib import Path

DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"

SUPPORTED_DATETIME_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S.%f",
)

_INTEGER_RE = re.compile(r"[+-]?\d+")


class LoadError(ValueError):
    """Error in input file with line number for easy debugging."""


def _parse_dimensions(raw: str, lineno: int) -> tuple[float, float, float]:
    """Parse 'LxWxH' positive finite dimensions in centimeters."""
    parts = raw.strip().lower().split("x")
    if len(parts) != 3:
        raise LoadError(f"line {lineno}: expected 'LxWxH', got {raw!r}")
    try:
        l, w, h = (float(p) for p in parts)
    except ValueError:
        raise LoadError(f"line {lineno}: non-numeric dimension in {raw!r}")
    if not all(math.isfinite(v) and v > 0 for v in (l, w, h)):
        raise LoadError(f"line {lineno}: dimensions must be > 0: {raw!r}")
    return l, w, h


def _parse_datetime(raw: str, lineno: int) -> datetime:
    """Parse a naive local timestamp containing both date and time."""
    cleaned = raw.strip()
    normalized = (
        f"{cleaned[:10]}T{cleaned[11:]}"
        if len(cleaned) > 10 and cleaned[10] == "t"
        else cleaned
    )
    for fmt in SUPPORTED_DATETIME_FORMATS:
        try:
            return datetime.strptime(normalized, fmt)
        except ValueError:
            pass

    try:
        iso_dt = datetime.fromisoformat(cleaned)
    except ValueError:
        iso_dt = None

    if iso_dt is not None:
        if iso_dt.tzinfo is not None:
            raise LoadError(
                f"line {lineno}: timezone-aware datetime is not supported: {raw!r}"
            )
        if not any(sep in cleaned for sep in (" ", "T", "t")) or ":" not in cleaned:
            raise LoadError(
                f"line {lineno}: missing time in datetime {raw!r}, "
                "expected '%Y-%m-%d %H:%M:%S' or '%Y-%m-%d %H:%M'"
            )

    raise LoadError(
        f"line {lineno}: bad datetime {raw!r}, expected '%Y-%m-%d %H:%M:%S' or '%Y-%m-%d %H:%M'"
    )


def _can_parse_dimensions(raw: str) -> bool:
    try:
        _parse_dimensions(raw, 0)
        return True
    except LoadError:
        return False


def _can_parse_float_token(raw: str) -> bool:
    try:
        float(raw.strip())
        return True
    except ValueError:
        return False


def _can_parse_int_token(raw: str) -> bool:
    return bool(_INTEGER_RE.fullmatch(raw.strip()))


def _can_parse_datetime(raw: str) -> bool:
    try:
        _parse_datetime(raw, 0)
        return True
    except LoadError:
        return False


def _is_valid_data_row(row: list[str]) -> bool:
    """Return True if all 5 fields parse as a complete valid order record."""
    if len(row) != 5:
        return False
    name, dims_raw, weight_raw, qty_raw, dt_raw = (c.strip() for c in row)
    if not name or not _can_parse_dimensions(dims_raw) or not _can_parse_datetime(dt_raw):
        return False
    if not _can_parse_float_token(weight_raw) or not _can_parse_int_token(qty_raw):
        return False
    weight = float(weight_raw)
    qty = int(qty_raw)
    return math.isfinite(weight) and weight > 0 and qty > 0


def _is_header_row(row: list[str]) -> bool:
    """Detect a 5-column header row in any language without dropping data rows.

    A first row is treated as a header only if it has exactly 5 non-empty labels
    (at least 3 containing letters) and none of columns 2..5 parse as dimensions,
    numeric weight, integer quantity, or a valid timestamp.
    """
    if len(row) != 5:
        return False
    cells = [c.strip() for c in row]
    if any(not cell for cell in cells):
        return False
    if sum(any(ch.isalpha() for ch in cell) for cell in cells) < 3:
        return False

    _, dims_raw, weight_raw, qty_raw, dt_raw = cells
    if (
        _can_parse_dimensions(dims_raw)
        or _can_parse_float_token(weight_raw)
        or _can_parse_int_token(qty_raw)
        or _can_parse_datetime(dt_raw)
    ):
        return False
    return True


def load_details(path: str | Path, *, has_header: bool = False) -> list[dict]:
    """
    Loads CSV and returns list of dicts (one row with qty=K becomes K records).

    Keys of each dict:
        order_id, part_name, length, width, height, weight, order_time
    """
    path = Path(path)
    details: list[dict] = []
    counter = 0

    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f, skipinitialspace=True)
        is_first_row = True
        for lineno, row in enumerate(reader, start=1):
            if not row or all(not c.strip() for c in row):
                continue
            if is_first_row:
                is_first_row = False
                if (has_header and not _is_valid_data_row(row)) or _is_header_row(row):
                    continue
            if len(row) != 5:
                raise LoadError(
                    f"line {lineno}: expected 5 fields, got {len(row)}: {row}"
                )

            name, dims_raw, weight_raw, qty_raw, dt_raw = (c.strip() for c in row)
            if not name:
                raise LoadError(f"line {lineno}: empty part name")

            length, width, height = _parse_dimensions(dims_raw, lineno)
            try:
                weight = float(weight_raw)
            except ValueError:
                raise LoadError(f"line {lineno}: bad weight {weight_raw!r}")
            if not math.isfinite(weight) or weight <= 0:
                raise LoadError(f"line {lineno}: weight must be > 0")
            if not _INTEGER_RE.fullmatch(qty_raw):
                raise LoadError(f"line {lineno}: bad quantity {qty_raw!r}")
            qty = int(qty_raw)
            if qty <= 0:
                raise LoadError(f"line {lineno}: quantity must be > 0")

            dt = _parse_datetime(dt_raw, lineno)

            for _ in range(qty):
                details.append({
                    "order_id": f"{name}@{dt.strftime(DATETIME_FORMAT)}#{counter}",
                    "part_name": name,
                    "length": length,
                    "width": width,
                    "height": height,
                    "weight": weight,
                    "order_time": dt,
                })
                counter += 1

    return details
