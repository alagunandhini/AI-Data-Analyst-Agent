import hmac
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
SAMPLE = Path(__file__).resolve().parent.parent / "sample_data" / "store_sales.csv"
COLORS = ["#4F46E5", "#0EA5E9", "#10B981", "#F59E0B", "#EF4444"]

# Static markup only: never put user data inside unsafe HTML.
STYLE = """
<style>
.block-container {max-width: 1050px; padding-top: 2.5rem;}
.hero {background: linear-gradient(120deg, #1E1B4B, #4F46E5 60%, #0EA5E9);
       border-radius: 18px; padding: 30px 34px; margin-bottom: 22px;}
.hero h1 {color: #fff; font-size: 2rem; margin: 0; padding: 0;}
.hero p {color: #E0E7FF; margin: 8px 0 0;}
[data-testid="stMetric"] {background: #fff; border-radius: 12px;}
.stButton button {border-radius: 10px; font-weight: 600;}
</style>
<div class="hero"><h1>AI Data Analyst</h1>
<p>Ask questions in plain English. Get answers, charts and the exact SQL behind them.</p></div>
"""


def call_api(path: str, **kwargs):
    try:
        res = requests.post(f"{API_URL}{path}", timeout=300, **kwargs)
        if res.ok:
            return res.json()
        detail = res.json().get("detail")
        st.error(detail if isinstance(detail, str) else "Please check your input.")
    except (requests.RequestException, ValueError):
        st.error("Could not reach the server. Please try again in a moment.")


def load(name: str, content: bytes):
    st.session_state.turns = []
    with st.spinner("Preparing your data"):
        st.session_state.dataset = call_api("/datasets", files={"file": (name, content)})


def suggestions(table: dict) -> list[str]:
    """Starter questions built from column types, with no model call."""
    def pick(*types):
        return [c["name"].replace("_", " ") for c in table["columns"]
                if c["type"].startswith(types) and not c["name"].endswith("id")]

    numbers, texts, dates = pick("BIGINT", "DOUBLE", "INTEGER"), pick("VARCHAR"), pick("DATE", "TIME")
    ideas = []
    if numbers and texts:
        ideas.append(f"Total {numbers[-1]} by {texts[0]}")
    if numbers and dates:
        ideas.append(f"Monthly trend of total {numbers[-1]}")
    if numbers and len(texts) > 1:
        ideas.append(f"Top 5 {texts[1]} by total {numbers[-1]}")
    return ideas or ["How many rows are there?"]


def show_answer(answer: dict, key: int):
    show = {"ok": st.markdown, "clarify": st.info, "out_of_scope": st.warning, "error": st.error}
    show[answer["status"]](answer["summary"])
    if answer["warning"]:
        st.warning(answer["warning"])
    if result := answer["result"]:
        frame = pd.DataFrame(result["rows"], columns=result["columns"])
        chart = answer["chart"]
        tabs = st.tabs((["Chart"] if chart else []) + ["Table", "SQL"])
        if chart:
            with tabs[0]:
                line = chart["type"] == "line"
                draw = px.line if line else px.bar
                data = frame.sort_values(chart["x"]) if line else frame
                figure = draw(data, x=chart["x"], y=chart["y"], color=chart["color"],
                              color_discrete_sequence=COLORS, template="plotly_white")
                figure.update_layout(margin=dict(l=10, r=10, t=20, b=10), height=380)
                st.plotly_chart(figure, key=f"chart_{key}", theme=None)
        with tabs[-2]:
            st.dataframe(frame, hide_index=True)
            st.download_button("Download CSV", frame.to_csv(index=False), "result.csv",
                               "text/csv", key=f"download_{key}")
            if result["truncated"]:
                st.caption("Only the first rows are shown.")
        with tabs[-1]:
            st.code(answer["sql"], language="sql")
    elif answer["sql"]:
        st.code(answer["sql"], language="sql")
    st.caption(f"{answer['latency_s']} s  ·  SQL attempts: {answer['attempts']}")


st.set_page_config(page_title="AI Data Analyst", page_icon="📊", layout="wide")
st.markdown(STYLE, unsafe_allow_html=True)

# Optional gate for the public demo, so strangers cannot use up the Gemini quota.
password = os.getenv("APP_PASSWORD", "")
if password and not st.session_state.get("allowed"):
    entered = st.text_input("Enter the demo password", type="password")
    if entered and hmac.compare_digest(entered.encode(), password.encode()):
        st.session_state.allowed = True
        st.rerun()
    if entered:
        st.error("Incorrect password.")
    st.stop()

st.session_state.setdefault("turns", [])

with st.sidebar:
    st.markdown("### 📊 Data source")
    file = st.file_uploader("CSV or Excel file", type=["csv", "xlsx"])
    if st.button("Load data", type="primary", disabled=not file, width="stretch"):
        load(file.name, file.getvalue())
    if st.button("Try sample data", width="stretch"):
        load(SAMPLE.name, SAMPLE.read_bytes())
    if st.button("New chat", width="stretch"):
        st.session_state.turns = []
    st.divider()
    st.caption("Queries are read-only. Sample values of personal columns are masked "
               "before they reach the AI. Please use non-sensitive data.")

dataset = st.session_state.get("dataset")
if not dataset:
    cards = [("🔎 Ask naturally", "No SQL knowledge needed. Follow-up questions work too."),
             ("🛡️ Checked and safe", "Every query is validated, read-only and time-limited."),
             ("📈 See the answer", "Summary, chart, table and the SQL used.")]
    for column, (title, text) in zip(st.columns(3), cards):
        with column.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(text)
    st.info("Upload a file in the sidebar, or click **Try sample data**.")
    st.stop()

tables = dataset["tables"]
missing = sum(c["null_count"] for t in tables for c in t["columns"])
metrics = [("Tables", len(tables)), ("Rows", sum(t["row_count"] for t in tables)),
           ("Columns", sum(len(t["columns"]) for t in tables)), ("Missing values", missing)]
for column, (label, value) in zip(st.columns(4), metrics):
    column.metric(label, f"{value:,}", border=True)

for warning in dataset["warnings"]:
    st.warning(warning)
with st.expander("Explore your data"):
    for table in tables:
        st.markdown(f"**{table['name']}**")
        st.dataframe(table["sample_rows"], hide_index=True)
        st.dataframe(table["columns"], hide_index=True)

picked = None
if not st.session_state.turns:
    st.markdown("##### Try asking")
    ideas = suggestions(tables[0])
    for column, idea in zip(st.columns(len(ideas)), ideas):
        if column.button(idea, width="stretch"):
            picked = idea

for i, turn in enumerate(st.session_state.turns):
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant"):
        show_answer(turn["answer"], i)

question = st.chat_input("Ask about your data", max_chars=500) or picked
if question:
    turns = st.session_state.turns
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
        with st.spinner("Analysing your data"):
            answer = call_api(f"/datasets/{dataset['dataset_id']}/query",
                              json={"question": question, "history": history})
        if answer:
            turns.append({"question": question, "answer": answer})
            show_answer(answer, len(turns) - 1)
