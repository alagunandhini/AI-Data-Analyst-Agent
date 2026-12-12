import json
import logging
import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.agent import build_graph
from app.config import DATA_DIR, LOG_FILE, MAX_UPLOAD_MB
from app.llm import LLMError
from app.loader import LoadError, load_into_duckdb
from app.schema import inspect_schema

logger = logging.getLogger("analyst")
app = FastAPI(title="AI Data Analyst Agent")
agent = build_graph()
DATA_DIR.mkdir(exist_ok=True)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    history: list["Turn"] = Field(default_factory=list, max_length=5)


class Turn(BaseModel):
    question: str = Field(max_length=500)
    sql: str = Field(default="", max_length=3000)
    note: str = Field(default="", max_length=1000)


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
    question = body.question
    history = [turn.model_dump() for turn in body.history]
    answer = {"status": "error", "sql": "", "result": None, "chart": None, "warning": "", "attempts": 0}
    try:
        answer = agent.invoke({"db_path": db_path, "question": question, "history": history})["answer"]
    except LLMError as exc:
        answer["summary"] = str(exc)
    except Exception:
        logger.exception("Query failed")
        answer["summary"] = "The AI service or the server failed. Please try again."

    latency = round(time.perf_counter() - start, 2)
    log_query(question=question, sql=answer["sql"], latency_s=latency,
              attempts=answer["attempts"], status=answer["status"],
              success=answer["status"] == "ok",
              error=answer["summary"] if answer["status"] == "error" else None)
    return {**answer, "latency_s": latency}
