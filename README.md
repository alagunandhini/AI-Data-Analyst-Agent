# AI Data Analyst Agent (Phase 1: upload, load, inspect)

    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env
    python -m pytest
    uvicorn app.main:app --reload          # terminal 1
    streamlit run ui/streamlit_app.py      # terminal 2

Then upload sample_data/sales_messy.csv.
