# AI Data Analyst Agent

Upload a CSV or Excel file, ask questions in plain English, and get a table, chart, short summary and the SQL used. The agent checks its SQL and retries up to 3 times.

## Architecture

```mermaid
flowchart LR
    U[User] --> S[Streamlit UI]
    S --> A[FastAPI]
    A --> L[(DuckDB file per upload)]
    A --> I
    subgraph Agent [LangGraph agent]
        I[Inspect] --> C[Classify]
        C --> G[Generate SQL]
        G --> V[Validate]
        V --> E[Execute]
        E --> R[Review]
        V --> R
        R -->|retry| G
        R --> O[Compose]
        C -->|unclear or unrelated| O
    end
    C -.-> M[Gemini API]
    G -.-> M
    E --> L
```

## Run locally

    python -m venv .venv
    .venv\Scripts\activate                 # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env                 # macOS/Linux: cp
    python -m pytest
    uvicorn app.main:app --reload          # terminal 1
    python -m streamlit run ui/streamlit_app.py   # terminal 2

Set `GEMINI_API_KEY` in `.env`.

## Run with Docker

    docker build -t ai-analyst .
    docker run --rm -p 8501:8501 --env-file .env ai-analyst

Open http://localhost:8501.

## Deploy on Render
Create a Web Service from this repository, choose Docker, and set `GEMINI_API_KEY`, `GEMINI_MODEL`, `APP_PASSWORD` and `MAX_UPLOAD_MB=5`. Free services sleep when idle and lose uploaded files.

## Evaluation (development set, 42 questions, gemini-3.5-flash-lite)

| Run | Passed | Change |
|---|---|---|
| Baseline | 36/41 (1 API error) | none |
| Second | 40/42 | clearer prompts |
| Third | 42/42 | date ranges added to the schema |

The same questions were used to improve the app, so expect lower accuracy on new data. Run it with `python -m evaluation.run_eval`.

## Design decisions
- **DuckDB:** SQL on uploaded files with no database server.
- **Safety:** parsed single-SELECT validation, read-only connection, timeout and row limit.
- **Privacy:** personal columns in sample rows are masked. Questions, column names and date ranges are sent to Gemini.
- **Streamlit:** quicker than React for a first version.

## Build phases
1. **Data:** upload, cleaning, schema inspector.
2. **SQL:** generation and safe execution.
3. **Agent:** LangGraph, self-correction, clarifying questions.
4. **Interface:** charts, chat, memory of 5 turns.
5. **Evaluation:** 42 questions and a report.
6. **Delivery:** Docker, deployment, documentation.

## Limitations
No Postgres source yet, no user accounts, no expiry of old files, library versions not pinned, one number column per chart.

**Live demo:** https://ai-data-analyst-agent-tzta.onrender.com/ (free hosting: first load can take about a minute)
