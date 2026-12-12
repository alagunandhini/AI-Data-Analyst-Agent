from datetime import date

from app.agent import with_history
from app.chart import choose_chart


def chart(columns, rows):
    return choose_chart({"columns": columns, "rows": rows})


def test_categories_give_a_bar_chart():
    assert chart(["model", "cost"], [["a", 1], ["b", 2]])["type"] == "bar"


def test_dates_and_months_give_a_line_chart():
    assert chart(["day", "cost"], [[date(2026, 1, 1), 1], [date(2026, 1, 2), 2]])["type"] == "line"
    assert chart(["month", "cost"], [[1, 5], [2, 6]])["y"] == "cost"


def test_single_value_has_no_chart():
    assert chart(["total"], [[5]]) is None


def test_history_reaches_the_prompt():
    state = {"question": "by model", "history": [{"question": "total cost", "sql": "SELECT 1"}]}
    text = with_history(state)
    assert text.startswith("by model") and "SELECT 1" in text
