"""Pick a chart from the shape of the result, without asking the model."""
import re
from datetime import date
from decimal import Decimal

TIME_NAME = re.compile(r"(^|_)(year|month|week|day|date|hour)(_|$)")
MAX_BARS = 30


def is_number(value) -> bool:
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def choose_chart(result: dict) -> dict | None:
    columns, rows = result["columns"], result["rows"]
    if len(rows) < 2 or len(columns) < 2:
        return None
    values = [[r[i] for r in rows if r[i] is not None] for i in range(len(columns))]
    # Month or year numbers are labels, not amounts to plot.
    numbers = [c for c, v in zip(columns, values)
               if v and all(map(is_number, v)) and not TIME_NAME.search(c)]
    labels = [c for c in columns if c not in numbers]
    if not numbers or not labels:
        return None

    x = labels[0]
    color = labels[1] if len(labels) > 1 else None
    x_values = values[columns.index(x)]
    over_time = bool(TIME_NAME.search(x)) or all(isinstance(v, date) for v in x_values)
    if not over_time and len(rows) > MAX_BARS:
        return None
    if not color and len(set(x_values)) < len(x_values):
        return None  # repeated labels would be silently added together
    return {"type": "line" if over_time else "bar", "x": x, "y": numbers[0], "color": color}
