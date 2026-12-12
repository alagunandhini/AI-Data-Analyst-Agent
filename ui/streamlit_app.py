import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")


def call_api(path: str, **kwargs):
    try:
        res = requests.post(f"{API_URL}{path}", timeout=120, **kwargs)
        if res.ok:
            return res.json()
        detail = res.json().get("detail")
        st.error(detail if isinstance(detail, str) else "Please check your input.")
    except (requests.RequestException, ValueError):
        st.error("Could not reach the server. Check that the API is running.")


st.title("AI Data Analyst")
file = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"])

if file and st.button("Load data"):
    st.session_state.pop("answer", None)
    st.session_state.dataset = call_api("/datasets", files={"file": (file.name, file.getvalue())})

if dataset := st.session_state.get("dataset"):
    for warning in dataset["warnings"]:
        st.warning(warning)
    with st.expander("Tables and sample rows"):
        for table in dataset["tables"]:
            st.subheader(f"{table['name']} ({table['row_count']} rows)")
            st.dataframe(table["columns"])
            st.dataframe(table["sample_rows"])

    question = st.text_input("Ask a question about your data", max_chars=500)
    if st.button("Ask") and question:
        with st.spinner("Writing and running SQL"):
            st.session_state.answer = call_api(
                f"/datasets/{dataset['dataset_id']}/query", json={"question": question}
            )

    if answer := st.session_state.get("answer"):
        if answer["sql"]:
            st.code(answer["sql"], language="sql")
        if answer["error"]:
            st.error(answer["error"])
        else:
            result = answer["result"]
            st.write(answer["explanation"])
            st.dataframe(pd.DataFrame(result["rows"], columns=result["columns"]))
            if result["truncated"]:
                st.info("Only the first rows are shown.")
            st.caption(f"Took {answer['latency_s']} seconds")
