# AI Data Analyst Agent

Upload a CSV or Excel file, ask questions in plain English, and get a table, chart, short summary and the SQL used.

## Setup

    python -m venv .venv
    .venv\Scripts\activate                 # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env                 # macOS/Linux: cp
    python -m pytest
    uvicorn app.main:app --reload          # terminal 1
    python -m streamlit run ui/streamlit_app.py   # terminal 2

In `.env`, set `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite`. Restart the API after editing it.

## Phase 1: Upload, clean and inspect
- **Built:** CSV/Excel loading into DuckDB, column name cleaning, missing values, mixed dates, schema inspector.
- **Try:** upload `sample_data/sales_messy.csv`.
- **Limits:** no Postgres source; old files are not deleted.

## Phase 2: SQL generation and safe execution
- **Built:** Gemini SQL, one-SELECT validator, read-only execution, timeout, row limit, sample masking, query log.
- **Try:** ask for a total of a numeric column.
- **Limits:** masking covers sample rows only; safe SQL can still be wrong.

## Phase 3: Agent workflow
- **Built:** LangGraph flow (inspect, classify, generate, validate, execute, review, compose) with up to 3 attempts.
- **Try:** ask something unrelated, or something vague.
- **Limits:** rule-based review cannot spot a plausible but wrong number.

## Phase 4: Charts, chat and memory
- **Built:** bar and line charts chosen by rules, chat screen, memory of the last 5 questions and SQL.
- **Try:** "total cost by model", then "now only the input cost".
- **Limits:** memory is lost when the browser page reloads; one value is plotted per chart.

## Phase 5: Evaluation
- **Built:** 42 questions over three made-up datasets, reference queries, and a report script.
- **Try:** `python -m evaluation.run_eval --check`, then `python -m evaluation.run_eval`. Results go to `evaluation/results.md`.
- **Limits:** small datasets; extra result columns are accepted; failure types come from the question category, so confirm them from the SQL.
