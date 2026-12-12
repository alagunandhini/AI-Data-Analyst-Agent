import pytest

from app.loader import LoadError, load_into_duckdb
from app.schema import inspect_schema


def test_messy_csv_is_cleaned(tmp_path):
    csv = b"Order Date,Amount,Amount,PIN\n23/02/2025,\"1,200\",N/A,011001\n2025-01-17,980,5,600001\n"
    db = tmp_path / "t.duckdb"
    load_into_duckdb("sales.csv", csv, db)
    table = inspect_schema(db)[0]
    types = {c["name"]: c["type"] for c in table["columns"]}
    assert types == {"order_date": "DATE", "amount": "BIGINT", "amount_1": "BIGINT", "pin": "VARCHAR"}
    assert table["row_count"] == 2


def test_unsupported_file_is_rejected(tmp_path):
    with pytest.raises(LoadError):
        load_into_duckdb("notes.txt", b"hi", tmp_path / "t.duckdb")


def test_dates_with_leading_zero_become_dates(tmp_path):
    db = tmp_path / "t.duckdb"
    load_into_duckdb("d.csv", b"day,pin\n03/03/2025,011001\n17/01/2025,600001\n", db)
    types = {c["name"]: c["type"] for c in inspect_schema(db)[0]["columns"]}
    assert types == {"day": "DATE", "pin": "VARCHAR"}
