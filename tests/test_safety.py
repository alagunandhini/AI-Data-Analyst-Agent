import duckdb
import pytest

from app.executor import QueryError, run_query
from app.masking import mask_rows
from app.validator import UnsafeSQL, validate_sql


@pytest.mark.parametrize("sql", [
    "SELECT * FROM sales",
    'SELECT region, SUM(amount) FROM "sales" GROUP BY region;',
    "WITH t AS (SELECT * FROM sales) SELECT COUNT(*) FROM t",
])
def test_safe_queries_pass(sql):
    validate_sql(sql, ["sales"])


@pytest.mark.parametrize("sql", [
    "DELETE FROM sales",
    "DROP TABLE sales",
    "UPDATE sales SET amount = 0",
    "INSERT INTO sales VALUES (1)",
    "ALTER TABLE sales ADD COLUMN x INT",
    "SELECT 1; DROP TABLE sales",
    "COPY sales TO 'out.csv'",
    "ATTACH 'x.db'",
    "SELECT * FROM read_csv('secrets.csv')",
    "SELECT * FROM 'secrets.csv'",
    "SELECT getenv('GEMINI_API_KEY')",
    "SELECT * FROM duckdb_settings",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM sales WHERE id IN (SELECT id FROM read_text('a'))",
])
def test_unsafe_queries_are_blocked(sql):
    with pytest.raises(UnsafeSQL):
        validate_sql(sql, ["sales"])


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "t.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE TABLE sales AS SELECT * FROM range(20) t(id)")
    return path


def test_row_limit(db):
    result = run_query(db, "SELECT * FROM sales", max_rows=5)
    assert len(result["rows"]) == 5 and result["truncated"]


def test_connection_is_read_only(db):
    with pytest.raises(QueryError):
        run_query(db, "DELETE FROM sales")


def test_timeout(db):
    with pytest.raises(QueryError, match="longer"):
        run_query(db, "SELECT SUM(a.range * b.range) FROM range(10000000) a, range(10000000) b",
                  timeout=0.2)


def test_masking():
    row = {"name": "Asha", "source": "mail a@b.com"}
    assert mask_rows([row]) == [{"name": "<hidden>", "source": "mail <email>"}]
