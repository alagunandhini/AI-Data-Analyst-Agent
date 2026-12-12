"""Allow one read-only SELECT over the uploaded tables, and nothing else."""
import json

import duckdb

BLOCKED_FUNCTIONS = {"getenv", "current_setting", "getvariable"}
SYSTEM_PREFIXES = ("duckdb_", "pragma_", "sqlite_", "pg_")


class UnsafeSQL(Exception):
    """An error whose message is safe to show to the user."""


def walk(node):
    """Yield every dictionary inside the parsed query tree."""
    if isinstance(node, dict):
        yield node
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            yield from walk(child)


def validate_sql(sql: str, tables: list[str]) -> None:
    # DuckDB's own parser, so we judge the query exactly as the engine reads it.
    with duckdb.connect() as con:
        tree = json.loads(con.execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()[0])
    if tree.get("error") or len(tree.get("statements", [])) != 1:
        raise UnsafeSQL("Only a single, valid SELECT statement is allowed.")

    nodes = list(walk(tree))
    allowed = {t.lower() for t in tables}
    for node in nodes:  # names defined by WITH clauses
        for cte in (node.get("cte_map") or {}).get("map", []):
            allowed.add(cte["key"].lower())

    for node in nodes:
        kind = node.get("type")
        if kind in ("TABLE_FUNCTION", "SHOW_REF"):
            raise UnsafeSQL("File, system and table functions are not allowed.")
        if kind == "BASE_TABLE":
            name = node.get("table_name", "").lower()
            outside = node.get("catalog_name") or node.get("schema_name") not in ("", None, "main")
            if outside or name not in allowed or name.startswith(SYSTEM_PREFIXES):
                raise UnsafeSQL("The query uses a table that is not in your data.")
        if str(node.get("function_name", "")).lower() in BLOCKED_FUNCTIONS:
            raise UnsafeSQL("The query uses a blocked function.")
