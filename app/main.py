import json
import logging
import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.config import DATA_DIR, LOG_FILE, MAX_UPLOAD_MB
from app.executor import QueryError, run_query
from app.llm import LLMError, generate_sql
from app.loader import LoadError, load_into_duckdb
from app.schema import inspect_schema
from app.validator import UnsafeSQL, validate_sql

logger = logging.getLogger("analyst")
app = FastAPI(title="AI Data Analyst Agent")
DATA_DIR.mkdir(exist_ok=True)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


def find_db(dataset_id: uuid.UUID):  # UUID type blocks path traversal
    db_path = DATA_DIR / f"{dataset_id.hex}.duckdb"
    if not db_path.exists():
        raise HTTPException(404, "Dataset not found. Please upload the file again.")
    return db_path


def log_query(**entry):
    LOG_FILE.parent.mkdir(exist_ok=True)
    entry["time"] = datetime.now(timezone.utc).isoformat()
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


# Plain `def`: FastAPI runs it in a thread pool, so slow work does not block the event loop.
@app.post("/datasets")
def upload_dataset(file: UploadFile):
    limit = MAX_UPLOAD_MB * 1024 * 1024
    content = file.file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, f"File is larger than {MAX_UPLOAD_MB} MB.")

    dataset_id = uuid.uuid4().hex
    db_path = DATA_DIR / f"{dataset_id}.duckdb"
    try:
        warnings = load_into_duckdb(file.filename or "", content, db_path)
        tables = inspect_schema(db_path)
    except LoadError as exc:
        db_path.unlink(missing_ok=True)
        raise HTTPException(400, str(exc))
    except Exception:
        db_path.unlink(missing_ok=True)
        logger.exception("Upload failed")
        raise HTTPException(500, "Something went wrong while loading the file.")
    return {"dataset_id": dataset_id, "tables": tables, "warnings": warnings}


@app.get("/datasets/{dataset_id}/schema")
def get_schema(dataset_id: uuid.UUID):
    return {"tables": inspect_schema(find_db(dataset_id))}


@app.post("/datasets/{dataset_id}/query")
def query(dataset_id: uuid.UUID, body: Question):
    db_path = find_db(dataset_id)
    start = time.perf_counter()
    sql, error, result = "", None, None
    try:
        tables = inspect_schema(db_path)
        answer = generate_sql(body.question, tables)
        sql, explanation = answer.sql.strip(), answer.explanation
        if sql:
            validate_sql(sql, [t["name"] for t in tables])
            result = run_query(db_path, sql)
        else:
            error = explanation
    except (LLMError, UnsafeSQL, QueryError) as exc:
        error = str(exc)
    except Exception:
        logger.exception("Query failed")
        error = "The AI service or the server failed. Check the API terminal and try again."

    latency = round(time.perf_counter() - start, 2)
    log_query(question=body.question, sql=sql, latency_s=latency, attempts=1,
              success=error is None, error=error)
    return {"sql": sql, "error": error, "latency_s": latency,
            "explanation": explanation if result else None, "result": result}
