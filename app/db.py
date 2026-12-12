from pathlib import Path

import duckdb


def open_readonly(db_path: Path):
    # One shared config: DuckDB rejects mixed settings for the same open file.
    return duckdb.connect(
        str(db_path),
        read_only=True,
        config={"enable_external_access": False, "memory_limit": "512MB"},
    )
