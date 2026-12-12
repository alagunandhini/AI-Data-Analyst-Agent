"""python -m evaluation.run_eval [--check] [--delay 4] [--limit 5]"""
import argparse
import math
import tempfile
import time
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from app.agent import build_graph
from app.config import GEMINI_MODEL
from app.executor import run_query
from app.loader import load_into_duckdb
from evaluation.questions import DATASETS, QUESTIONS

HERE = Path(__file__).parent
FAILURES = {"join": "wrong join", "aggregation": "wrong aggregation", "column": "ambiguous column",
            "date": "bad date handling", "filter": "wrong filter", "follow-up": "lost context",
            "chart": "wrong chart data", "behaviour": "wrong behaviour"}


def is_number(v):
    return isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)


def same(a, b):
    if is_number(a) and is_number(b):
        return math.isclose(float(a), float(b), abs_tol=0.01)
    if isinstance(a, (date, datetime)) or isinstance(b, (date, datetime)):
        return str(a)[:10] == str(b)[:10]
    return str(a).strip().lower() == str(b).strip().lower()


def row_matches(expected, actual):
    """Every expected value is in the actual row. Extra columns are allowed."""
    left = list(actual)
    for value in expected:
        hit = next((i for i, other in enumerate(left) if same(value, other)), None)
        if hit is None:
            return False
        left.pop(hit)
    return True


def rows_match(expected, actual, ordered=False, numbers_only=False):
    if numbers_only:
        expected = [[v for v in r if is_number(v)] for r in expected]
    if len(expected) != len(actual):
        return False
    if ordered:
        return all(map(row_matches, expected, actual))
    left = list(actual)
    for row in expected:
        hit = next((i for i, other in enumerate(left) if row_matches(row, other)), None)
        if hit is None:
            return False
        left.pop(hit)
    return True


def load_datasets(folder: Path) -> dict:
    paths = {}
    for name, files in DATASETS.items():
        paths[name] = folder / f"{name}.duckdb"
        for file in files:
            load_into_duckdb(file, (HERE / "data" / file).read_bytes(), paths[name])
    return paths


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def evaluate(agent, db, case):
    dataset, category, question, reference, *extra = case
    options = extra[0] if extra else {}
    start = time.perf_counter()
    try:
        answer = agent.invoke({"db_path": db, "question": question,
                               "history": options.get("history", [])})["answer"]
    except Exception as exc:  # API limits and outages are not wrong answers
        return {"failure": "service error", "sql": type(exc).__name__, "latency": None, "retries": None}

    if reference in ("clarify", "out_of_scope"):
        correct = answer["status"] == reference
    elif answer["status"] == "ok":
        expected = run_query(db, reference)["rows"]
        correct = rows_match(expected, answer["result"]["rows"],
                             options.get("ordered", False), options.get("numbers_only", False))
    else:
        correct = False
    failure = "" if correct else FAILURES[category]
    if failure and reference not in ("clarify", "out_of_scope") and answer["status"] != "ok":
        failure = f"no answer ({answer['status']})"
    return {"failure": failure, "sql": answer["sql"] or (answer["summary"] if failure else ""), "latency": time.perf_counter() - start,
            "retries": max(answer["attempts"] - 1, 0) if answer["attempts"] else None}


def mean(values):
    values = [v for v in values if v is not None]
    return f"{sum(values) / len(values):.2f}" if values else "n/a"


def report(cases, outcomes):
    done = [o for o in outcomes if o["failure"] != "service error"]
    passed = sum(not o["failure"] for o in done)
    lines = [f"# Evaluation, {datetime.now():%Y-%m-%d %H:%M}, {GEMINI_MODEL}", "",
             "| Metric | Value |", "|---|---|",
             f"| Questions completed | {len(done)} of {len(outcomes)} |",
             f"| Accuracy | {passed}/{len(done)}" + (f" ({passed / len(done):.0%}) |" if done else " |"),
             f"| Average latency (s) | {mean(o['latency'] for o in done)} |",
             f"| Average retries (SQL questions) | {mean(o['retries'] for o in done)} |",
             "", "| Failure type | Count |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in Counter(o["failure"] for o in outcomes if o["failure"]).most_common()]
    lines += ["", "| # | Question | Result | SQL |", "|---|---|---|---|"]
    lines += [f"| {i} | {cell(c[2])} | {o['failure'] or 'pass'} | {cell(o['sql'])} |"
              for i, (c, o) in enumerate(zip(cases, outcomes), 1)]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="write ground truth only, no API calls")
    parser.add_argument("--delay", type=float, default=4, help="seconds between questions")
    parser.add_argument("--limit", type=int, default=len(QUESTIONS))
    args = parser.parse_args()
    cases = QUESTIONS[: args.limit]

    with tempfile.TemporaryDirectory() as folder:
        paths = load_datasets(Path(folder))
        if args.check:
            lines = ["| # | Question | Correct answer |", "|---|---|---|"]
            for i, case in enumerate(cases, 1):
                ref = case[3]
                truth = ref if ref in ("clarify", "out_of_scope") else run_query(paths[case[0]], ref)["rows"]
                lines.append(f"| {i} | {cell(case[2])} | {cell(truth)} |")
            (HERE / "ground_truth.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
            print("Wrote evaluation/ground_truth.md")
            return

        agent, outcomes = build_graph(), []
        for i, case in enumerate(cases, 1):
            outcomes.append(evaluate(agent, paths[case[0]], case))
            print(f"{i}/{len(cases)} {outcomes[-1]['failure'] or 'pass'}: {case[2]}")
            time.sleep(args.delay)

    text = report(cases, outcomes)
    for name in ("results.md", f"results_{datetime.now():%m%d_%H%M}.md"):
        (HERE / name).write_text(text, encoding="utf-8")
    print("Saved evaluation/results.md")


if __name__ == "__main__":
    main()
