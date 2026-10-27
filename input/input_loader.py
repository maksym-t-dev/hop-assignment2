"""Parsing vstupného CSV so zoznamom objednávok na súčiastky."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


class LoadError(ValueError):
    """Chyba vo vstupnom súbore — s číslom riadku pre ľahké debugovanie."""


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
    try:
        return datetime.strptime(raw.strip(), DATETIME_FORMAT)
    except ValueError:
        raise LoadError(
            f"line {lineno}: bad datetime {raw!r}, expected {DATETIME_FORMAT}"
        )


def load_details(path: str | Path, *, has_header: bool = False) -> list[dict]:
    """
    Načíta CSV a vráti zoznam dict-ov (jeden riadok s qty=K → K záznamov).

    Ключі кожного dict (контракт з учасником №2):
        order_id, part_name, length, width, height, weight, order_time
    """
    path = Path(path)
    details: list[dict] = []
    counter = 0

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f, skipinitialspace=True)
        for lineno, row in enumerate(reader, start=1):
            if not row or all(not c.strip() for c in row):
                continue
            if has_header and lineno == 1:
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
                    "order_id":   f"{name}@{dt.strftime(DATETIME_FORMAT)}#{counter}",
                    "part_name":  name,
                    "length":     length,
                    "width":      width,
                    "height":     height,
                    "weight":     weight,
                    "order_time": dt,
                })
                counter += 1

    return details