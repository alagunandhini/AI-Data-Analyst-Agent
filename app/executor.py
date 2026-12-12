import math
import threading
from pathlib import Path

import duckdb

from app.config import MAX_ROWS, QUERY_TIMEOUT_S
from app.db import open_readonly
from app.loader import clean_names


class QueryError(Exception):
    """An error whose message is safe to show to the user."""


def run_query(db_path: Path, sql: str, max_rows: int = MAX_ROWS, timeout: float = QUERY_TIMEOUT_S):
    with open_readonly(db_path) as con:
        timer = threading.Timer(timeout, con.interrupt)
        timer.start()
        try:
            cursor = con.execute(sql)
            rows = cursor.fetchmany(max_rows + 1)  # one extra tells us it was cut off
            columns = clean_names(d[0] for d in cursor.description)
        except duckdb.InterruptException as exc:
            raise QueryError(f"The query took longer than {timeout:g} seconds.") from exc
        except duckdb.Error as exc:
            raise QueryError("The generated query failed to run. Try rephrasing the question.") from exc
        finally:
            timer.cancel()

    # NaN and infinity are not valid JSON.
    safe = [[None if isinstance(v, float) and not math.isfinite(v) else v for v in r]
            for r in rows[:max_rows]]
    return {"columns": columns, "rows": safe, "truncated": len(rows) > max_rows}
