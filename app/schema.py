"""Schema inspector: becomes the first LangGraph node in Phase 3."""
from pathlib import Path
from typing import TypedDict

import duckdb


class ColumnInfo(TypedDict):
    name: str
    type: str
    null_count: int


class TableInfo(TypedDict):
    name: str
    row_count: int
    columns: list[ColumnInfo]
    sample_rows: list[dict]


def inspect_schema(db_path: Path) -> list[TableInfo]:
    tables: list[TableInfo] = []
    with duckdb.connect(str(db_path), read_only=True) as con:
        for (table,) in con.execute("SHOW TABLES").fetchall():
            described = con.execute(f'DESCRIBE "{table}"').fetchall()
            # COUNT(col) skips NULLs, so one query gives rows and nulls per column.
            counts = ", ".join(f'COUNT("{row[0]}")' for row in described)
            total, *filled = con.execute(f'SELECT COUNT(*), {counts} FROM "{table}"').fetchone()

            sample = con.execute(f'SELECT * FROM "{table}" LIMIT 5')
            names = [d[0] for d in sample.description]
            tables.append({
                "name": table,
                "row_count": total,
                "columns": [
                    {"name": row[0], "type": row[1], "null_count": total - n}
                    for row, n in zip(described, filled)
                ],
                "sample_rows": [dict(zip(names, r)) for r in sample.fetchall()],
            })
    return tables
