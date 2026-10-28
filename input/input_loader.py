"""Parsing input CSV with parts orders list."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


class LoadError(ValueError):
    """Error in input file with line number for easy debugging."""


def _parse_dimensions(raw: str, lineno: int) -> tuple[float, float, float]:
    parts = raw.strip().lower().split("x")
    if len(parts) != 3:
        raise LoadError(f"line {lineno}: expected 'LxWxH', got {raw!r}")
    try:
        l, w, h = (float(p) for p in parts)
    except ValueError:
        raise LoadError(f"line {lineno}: non-numeric dimension in {raw!r}")
    if min(l, w, h) <= 0:
        raise LoadError(f"line {lineno}: dimensions must be > 0: {raw!r}")
    return l, w, h


def _parse_datetime(raw: str, lineno: int) -> datetime:
    cleaned = raw.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(cleaned)
    except ValueError:
        raise LoadError(
            f"line {lineno}: bad datetime {raw!r}, expected '%Y-%m-%d %H:%M:%S' or '%Y-%m-%d %H:%M'"
        )


def _is_header_row(row: list[str]) -> bool:
    if len(row) < 5:
        return True
    first = row[0].strip().lower()
    common_headers = {
        "part", "part_name", "part name", "name", "id", "order_id", "dimensions",
        "dimension", "weight", "quantity", "qty", "date_time", "datetime", "order_time"
    }
    if first in common_headers:
        return True
    second = row[1].strip().lower()
    if second in common_headers or "x" not in second:
        return True
    try:
        dims = second.split("x")
        if len(dims) != 3 or not all(float(x) > 0 for x in dims):
            return True
    except ValueError:
        return True
    try:
        if float(row[2].strip()) <= 0:
            return True
    except ValueError:
        return True
    try:
        if int(row[3].strip()) <= 0:
            return True
    except ValueError:
        return True
    return False


def load_details(path: str | Path, *, has_header: bool = False) -> list[dict]:
    """
    Loads CSV and returns list of dicts (one row with qty=K becomes K records).

    Keys of each dict:
        order_id, part_name, length, width, height, weight, order_time
    """
    path = Path(path)
    details: list[dict] = []
    counter = 0

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f, skipinitialspace=True)
        is_first_row = True
        for lineno, row in enumerate(reader, start=1):
            if not row or all(not c.strip() for c in row):
                continue
            if is_first_row:
                is_first_row = False
                if has_header or _is_header_row(row):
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
            if weight <= 0:
                raise LoadError(f"line {lineno}: weight must be > 0")
            try:
                qty = int(qty_raw)
            except ValueError:
                raise LoadError(f"line {lineno}: bad quantity {qty_raw!r}")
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
