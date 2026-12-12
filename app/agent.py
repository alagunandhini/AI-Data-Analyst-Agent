"""inspect -> classify -> generate -> validate -> execute -> review -> compose"""
import re
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.chart import choose_chart
from app.executor import QueryError, run_query
from app.llm import classify_question, generate_sql
from app.schema import inspect_schema
from app.validator import UnsafeSQL, validate_sql

MAX_ATTEMPTS = 3


class AgentState(TypedDict, total=False):
    db_path: Path
    question: str
    history: list[dict]
    tables: list
    label: str
    message: str
    sql: str
    explanation: str
    tried: list[str]
    attempts: int
    error: str   # safe to show the user
    detail: str  # fed back to the model
    feedback: str
    result: dict | None
    warning: str
    answer: dict


def suspicious(result: dict) -> str:
    rows = result["rows"]
    if not rows:
        return "The query returned no rows."
    for i, name in enumerate(result["columns"]):
        if all(row[i] is None for row in rows):
            return f"Column {name} is entirely empty."
    return ""


def with_history(state) -> str:
    """Add earlier turns so follow-ups such as 'break that down' make sense."""
    lines = []
    for turn in state.get("history", []):
        lines.append(f"User: {turn['question']}")
        if turn.get("sql"):
            lines.append(f"SQL used: {turn['sql']}")
        if turn.get("note"):
            lines.append(f"Assistant asked: {turn['note']}")
    if not lines:
        return state["question"]
    past = "\n".join(lines)
    return (f"{state['question']}\n\nEarlier conversation, use it only if the question "
            f"above refers to it:\n{past}")


def build_graph(classify=classify_question, generate=generate_sql):
    def inspect(state):
        return {"tables": inspect_schema(state["db_path"])}

    def classify_node(state):
        c = classify(with_history(state), state["tables"])
        return {"label": c.label, "message": c.message}

    def generate_node(state):
        answer = generate(with_history(state), state["tables"], state.get("feedback", ""))
        sql = answer.sql.strip()
        return {
            "sql": sql, "explanation": answer.explanation,
            "attempts": state.get("attempts", 0) + 1,
            "tried": state.get("tried", []) + [sql],
            "error": "" if sql else answer.explanation,
            "detail": "", "result": None, "warning": "",
        }

    def validate_node(state):
        try:
            validate_sql(state["sql"], [t["name"] for t in state["tables"]])
        except UnsafeSQL as exc:
            return {"error": str(exc), "detail": str(exc)}
        return {}

    def execute_node(state):
        try:
            return {"result": run_query(state["db_path"], state["sql"])}
        except QueryError as exc:
            # Database errors can quote data values, so hide quoted text.
            detail = re.sub(r"'[^']*'", "'<value>'", str(exc.__cause__))
            return {"error": str(exc), "detail": f"{exc} {detail}"}

    def review_node(state):
        problem, warning = state.get("detail", ""), ""
        if not state.get("error"):
            problem = warning = suspicious(state["result"])
            # An empty result can be correct: if the model repeats itself, accept it.
            if state["tried"].count(state["sql"]) > 1:
                problem = ""
        retry = bool(problem) and state["attempts"] < MAX_ATTEMPTS
        feedback = f"Previous SQL: {state['sql']}\nProblem: {problem}\nFix it if it is wrong."
        return {"feedback": feedback if retry else "", "warning": warning}

    def compose_node(state):
        answer = {"sql": state.get("sql", ""), "attempts": state.get("attempts", 0),
                  "result": None, "chart": None, "warning": state.get("warning", "")}
        if state["label"] != "answerable":
            status = "clarify" if state["label"] == "ambiguous" else "out_of_scope"
            answer.update(status=status, summary=state["message"])
        elif state.get("error"):
            answer.update(status="error", summary=state["error"])
        else:
            # Built in code, so result values are never sent to the model.
            result = state["result"]
            rows, columns = result["rows"], result["columns"]
            if len(rows) == 1 and len(columns) == 1:
                value = rows[0][0]
                value = round(value, 6) if isinstance(value, float) else value
                lead = f"The answer is {value}."
            else:
                lead = f"Found {len(rows)} {'row' if len(rows) == 1 else 'rows'}."
            answer.update(status="ok", summary=f"{lead} {state['explanation']}", result=result, chart=choose_chart(result))
        return {"answer": answer}

    graph = StateGraph(AgentState)
    for name, node in [
        ("inspect", inspect), ("classify", classify_node), ("generate", generate_node),
        ("validate", validate_node), ("execute", execute_node),
        ("review", review_node), ("compose", compose_node),
    ]:
        graph.add_node(name, node)
    graph.add_edge(START, "inspect")
    graph.add_edge("inspect", "classify")
    graph.add_conditional_edges(
        "classify", lambda s: "generate" if s["label"] == "answerable" else "compose",
        ["generate", "compose"])
    graph.add_conditional_edges(
        "generate", lambda s: "validate" if s["sql"] else "compose", ["validate", "compose"])
    graph.add_conditional_edges(
        "validate", lambda s: "review" if s.get("error") else "execute", ["review", "execute"])
    graph.add_edge("execute", "review")
    graph.add_conditional_edges(
        "review", lambda s: "generate" if s["feedback"] else "compose", ["generate", "compose"])
    graph.add_edge("compose", END)
    return graph.compile()
