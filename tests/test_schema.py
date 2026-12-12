from app.loader import load_into_duckdb
from app.schema import inspect_schema


def test_date_range_covers_all_rows(tmp_path):
    db = tmp_path / "t.duckdb"
    rows = "".join(f"2025-03-{d:02d}\n" for d in range(1, 8))
    load_into_duckdb("d.csv", f"day\n{rows}2025-04-03\n".encode(), db)
    column = inspect_schema(db)[0]["columns"][0]
    assert str(column["min"]) == "2025-03-01" and str(column["max"]) == "2025-04-03"
