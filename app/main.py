import logging
import uuid

from fastapi import FastAPI, HTTPException, UploadFile

from app.config import DATA_DIR, MAX_UPLOAD_MB
from app.loader import LoadError, load_into_duckdb
from app.schema import inspect_schema

logger = logging.getLogger("analyst")
app = FastAPI(title="AI Data Analyst Agent")
DATA_DIR.mkdir(exist_ok=True)


# Plain `def`: FastAPI runs it in a thread pool, so parsing does not block the event loop.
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
def get_schema(dataset_id: uuid.UUID):  # UUID type blocks path traversal
    db_path = DATA_DIR / f"{dataset_id.hex}.duckdb"
    if not db_path.exists():
        raise HTTPException(404, "Dataset not found. Please upload the file again.")
    return {"tables": inspect_schema(db_path)}
