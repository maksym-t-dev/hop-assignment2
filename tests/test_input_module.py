"""Unit and regression tests for the `input` package (input_loader & validator_input)."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

import pytest

from input import (
    LoadError,
    SORT_STRATEGIES,
    load_details,
    prepare,
    shift_group,
    split_possible,
)


@pytest.mark.parametrize("part_name", ["ID", "Part", "Name", "Order_ID", "Weight", "Qty"])
def test_headerless_first_row_with_keyword_part_name_is_preserved(
    tmp_path: Path, part_name: str
) -> None:
    csv_file = tmp_path / "no_header.csv"
    csv_file.write_text(
        f"{part_name},50x50x50,20,3,2025-09-16 08:00:00\n"
        "Other,40x30x10,10,1,2025-09-16 08:05:00\n",
        encoding="utf-8",
    )
    loaded = load_details(csv_file)
    assert len(loaded) == 4
    assert [d["part_name"] for d in loaded] == [part_name, part_name, part_name, "Other"]

    # Even if an external caller mistakenly sets has_header=True based on column 1,
    # a complete valid order row must never be silently dropped.
    loaded_forced = load_details(csv_file, has_header=True)
    assert len(loaded_forced) == 4


@pytest.mark.parametrize(
    "header_line",
    [
        "suciastka,rozmery,hmotnost,pocet,cas",
        "názov,dĺžkaxšírkaxvýška,hmotnosť,počet,dátum_a_čas",
        "Item,Size,Mass,Qty,Timestamp",
        "Part,LxWxH,kg,#,Time",
        "\ufeffsuciastka,rozmery,hmotnost,pocet,cas",
    ],
)
def test_localized_and_custom_headers_are_autodetected(
    tmp_path: Path, header_line: str
) -> None:
    csv_file = tmp_path / "localized.csv"
    csv_file.write_text(
        f"{header_line}\nMR-009,40x30x10,8,2,2025-09-16 01:40:17\n",
        encoding="utf-8",
    )
    loaded = load_details(csv_file)
    assert len(loaded) == 2
    assert all(d["part_name"] == "MR-009" for d in loaded)


def test_empty_and_header_only_files_return_empty_list(tmp_path: Path) -> None:
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")
    assert load_details(empty_csv) == []

    header_only = tmp_path / "header_only.csv"
    header_only.write_text("suciastka,rozmery,hmotnost,pocet,cas\n\n", encoding="utf-8")
    assert load_details(header_only) == []


@pytest.mark.parametrize(
    "bad_line",
    [
        "---,---,---,---,---",
        "MR-009,40x30x10,8,1,2025-09-16",
        "MR-009,40x30x10,8,1,2025-09-16T08:00:00+02:00",
        "MR-009,40x30x10,8,1,2025-09-16T08:00:00Z",
        "MR-009,40x30x10,8,1_0,2025-09-16 08:00:00",
        "MR-009,40x30x10,8,2.5,2025-09-16 08:00:00",
        " ,40x30x10,8,1,2025-09-16 08:00:00",
    ],
)
def test_strict_datetime_and_quantity_validation_raises_load_error(
    tmp_path: Path, bad_line: str
) -> None:
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text(bad_line + "\n", encoding="utf-8")
    with pytest.raises(LoadError):
        load_details(csv_file)


def test_iso_t_separator_and_fractional_seconds_supported(tmp_path: Path) -> None:
    csv_file = tmp_path / "iso.csv"
    csv_file.write_text(
        "P1,20x20x20,5,1,2025-09-16T08:00:00\n"
        "P2,20x20x20,5,1,2025-09-16t12:00\n"
        "P3,20x20x20,5,1,2025-09-16 23:59:59.250000\n",
        encoding="utf-8",
    )
    loaded = load_details(csv_file)
    assert len(loaded) == 3
    assert loaded[0]["order_time"] == datetime(2025, 9, 16, 8, 0, 0)
    assert loaded[1]["order_time"] == datetime(2025, 9, 16, 12, 0, 0)
    assert loaded[2]["order_time"] == datetime(2025, 9, 16, 23, 59, 59, 250000)


def test_prepare_does_not_mutate_input_dicts() -> None:
    details = [
        {
            "order_id": "A-1",
            "part_name": "Block",
            "length": 100.0,
            "width": 80.0,
            "height": 40.0,
            "weight": 25.0,
            "order_time": datetime(2025, 9, 16, 9, 0, 0),
        },
        {
            "order_id": "B-1",
            "part_name": "Heavy",
            "length": 100.0,
            "width": 80.0,
            "height": 40.0,
            "weight": 250.0,
            "order_time": datetime(2025, 9, 16, 9, 0, 0),
        },
    ]
    snapshot = deepcopy(details)
    grouped = prepare(details, strategy="area_desc")

    assert details == snapshot
    assert all("group" not in d for d in details)
    assert grouped["2025-09-16_AM"][0]["group"] == "2025-09-16_AM"
    assert grouped["unplaced:overweight"][0]["group"] == "unplaced:overweight"


def test_order_time_strategy_preserves_csv_order_within_same_timestamp() -> None:
    ts = datetime(2025, 9, 16, 8, 0, 0)
    names = [f"Z-{i}" if i % 2 == 0 else f"A-{i}" for i in range(15)]
    details = [
        {
            "order_id": f"{name}@2025-09-16 08:00:00#{i}",
            "part_name": name,
            "length": 30.0,
            "width": 20.0,
            "height": 10.0,
            "weight": 5.0,
            "order_time": ts,
        }
        for i, name in enumerate(names)
    ]
    grouped = prepare(details, strategy="order_time")
    ordered_ids = [d["order_id"] for d in grouped["2025-09-16_AM"]]
    assert ordered_ids == [d["order_id"] for d in details]


def test_min_area_desc_and_string_shift_group() -> None:
    assert shift_group("2025-09-16 11:59:59") == "2025-09-16_AM"
    assert shift_group("2025-09-16 12:00:00") == "2025-09-16_PM"
    assert "min_area_desc" in SORT_STRATEGIES

    details = [
        {
            "order_id": "1",
            "part_name": "TallThin",
            "length": 400.0,
            "width": 20.0,
            "height": 20.0,  # min face = 400, max face = 8000
            "weight": 10.0,
            "order_time": "2025-09-16 08:00:00",
        },
        {
            "order_id": "2",
            "part_name": "FlatCube",
            "length": 50.0,
            "width": 50.0,
            "height": 50.0,  # min face = 2500, max face = 2500
            "weight": 10.0,
            "order_time": "2025-09-16 08:00:00",
        },
    ]
    by_min_face = prepare(details, strategy="min_area_desc")["2025-09-16_AM"]
    assert [d["order_id"] for d in by_min_face] == ["2", "1"]


@pytest.mark.parametrize(
    ("field", "bad_val"),
    [
        ("length", 0.0),
        ("width", -10.0),
        ("height", float("nan")),
        ("weight", float("nan")),
        ("weight", float("inf")),
        ("weight", 0.0),
    ],
)
def test_split_possible_rejects_nonpositive_or_nonfinite_numbers(
    field: str, bad_val: float
) -> None:
    item = {
        "order_id": "X",
        "part_name": "Bad",
        "length": 20.0,
        "width": 20.0,
        "height": 20.0,
        "weight": 5.0,
        "order_time": datetime(2025, 9, 16, 8, 0, 0),
    }
    item[field] = bad_val
    with pytest.raises(ValueError):
        split_possible([item])


def test_prepare_rejects_timezone_aware_datetime() -> None:
    item = {
        "order_id": "TZ",
        "part_name": "Aware",
        "length": 20.0,
        "width": 20.0,
        "height": 20.0,
        "weight": 5.0,
        "order_time": datetime(2025, 9, 16, 8, 0, 0, tzinfo=timezone.utc),
    }
    with pytest.raises(ValueError, match="Timezone-aware"):
        prepare([item])
