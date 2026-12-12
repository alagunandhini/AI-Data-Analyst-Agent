import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.title("AI Data Analyst")
file = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"])

if file and st.button("Load data"):
    st.session_state.pop("dataset", None)
    try:
        res = requests.post(
            f"{API_URL}/datasets", files={"file": (file.name, file.getvalue())}, timeout=120
        )
        if res.ok:
            st.session_state.dataset = res.json()
        else:
            st.error(res.json().get("detail", "Upload failed."))
    except (requests.RequestException, ValueError):
        st.error("Could not reach the server. Check that the API is running.")

if dataset := st.session_state.get("dataset"):
    for warning in dataset["warnings"]:
        st.warning(warning)
    for table in dataset["tables"]:
        st.subheader(f"{table['name']} ({table['row_count']} rows)")
        st.dataframe(table["columns"])
        st.caption("Sample rows")
        st.dataframe(table["sample_rows"])
