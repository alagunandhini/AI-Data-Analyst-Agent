import hmac
import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")


def call_api(path: str, **kwargs):
    try:
        res = requests.post(f"{API_URL}{path}", timeout=300, **kwargs)
        if res.ok:
            return res.json()
        detail = res.json().get("detail")
        st.error(detail if isinstance(detail, str) else "Please check your input.")
    except (requests.RequestException, ValueError):
        st.error("Could not reach the server. Check that the API is running.")


def show_answer(answer: dict, key: int):
    show = {"ok": st.write, "clarify": st.info, "out_of_scope": st.warning, "error": st.error}
    show[answer["status"]](answer["summary"])
    if answer["warning"]:
        st.warning(answer["warning"])
    if result := answer["result"]:
        frame = pd.DataFrame(result["rows"], columns=result["columns"])
        if chart := answer["chart"]:
            draw = px.line if chart["type"] == "line" else px.bar
            data = frame.sort_values(chart["x"]) if chart["type"] == "line" else frame
            figure = draw(data, x=chart["x"], y=chart["y"], color=chart["color"])
            st.plotly_chart(figure, key=f"chart_{key}")
        st.dataframe(frame)
        if result["truncated"]:
            st.info("Only the first rows are shown.")
    if answer["sql"]:
        st.code(answer["sql"], language="sql")
    st.caption(f"Attempts: {answer['attempts']}. Took {answer['latency_s']} seconds.")


st.title("AI Data Analyst")

# Optional gate for the public demo, so strangers cannot use up the Gemini quota.
password = os.getenv("APP_PASSWORD", "")
if password and not st.session_state.get("allowed"):
    entered = st.text_input("Password", type="password")
    if hmac.compare_digest(entered.encode(), password.encode()):
        st.session_state.allowed = True
        st.rerun()
    st.stop()
turns = st.session_state.setdefault("turns", [])

with st.sidebar:
    file = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"])
    if file and st.button("Load data"):
        turns.clear()
        st.session_state.dataset = call_api(
            "/datasets", files={"file": (file.name, file.getvalue())}
        )
    if st.button("New chat"):
        turns.clear()

dataset = st.session_state.get("dataset")
if not dataset:
    st.info("Upload a file in the sidebar, then click Load data.")
    st.stop()

for warning in dataset["warnings"]:
    st.warning(warning)
with st.expander("Tables and sample rows"):
    for table in dataset["tables"]:
        st.subheader(f"{table['name']} ({table['row_count']} rows)")
        st.dataframe(table["columns"])
        st.dataframe(table["sample_rows"])

for i, turn in enumerate(turns):
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant"):
        show_answer(turn["answer"], i)

if question := st.chat_input("Ask about your data", max_chars=500):
    st.chat_message("user").write(question)
    history = [
        {
            "question": t["question"],
            "sql": t["answer"]["sql"][:3000],
            "note": t["answer"]["summary"][:1000] if t["answer"]["status"] == "clarify" else "",
        }
        for t in turns[-5:]
    ]
    with st.chat_message("assistant"):
        with st.spinner("Working on it"):
            answer = call_api(
                f"/datasets/{dataset['dataset_id']}/query",
                json={"question": question, "history": history},
            )
        if answer:
            turns.append({"question": question, "answer": answer})
            show_answer(answer, len(turns) - 1)
