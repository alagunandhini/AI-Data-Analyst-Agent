"""Uses a fake model, so these tests need no API key."""
import duckdb
import pytest

from app.agent import build_graph
from app.llm import Classification, SQLAnswer


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "t.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE TABLE sales AS SELECT * FROM range(5) t(id)")
    return path


def run(db, sqls, label="answerable"):
    replies = iter(sqls)
    graph = build_graph(
        classify=lambda q, t: Classification(label=label, message="Which one?"),
        generate=lambda q, t, f: SQLAnswer(sql=next(replies), explanation="x"),
    )
    return graph.invoke({"db_path": db, "question": "q"})["answer"]


def test_corrects_a_bad_query(db):
    answer = run(db, ["SELECT nope FROM sales", "SELECT COUNT(*) FROM sales"])
    assert answer["status"] == "ok" and answer["attempts"] == 2


def test_stops_after_three_attempts(db):
    answer = run(db, ["DROP TABLE sales"] * 3)
    assert answer["status"] == "error" and answer["attempts"] == 3


def test_repeated_empty_result_is_accepted_with_warning(db):
    answer = run(db, ["SELECT * FROM sales WHERE id > 99"] * 2)
    assert answer["status"] == "ok" and answer["warning"]


def test_ambiguous_question_writes_no_sql(db):
    answer = run(db, [], label="ambiguous")
    assert answer["status"] == "clarify" and answer["sql"] == ""
