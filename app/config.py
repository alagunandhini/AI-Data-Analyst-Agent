import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LOG_FILE = ROOT / "logs" / "queries.jsonl"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
DATE_DAYFIRST = os.getenv("DATE_DAYFIRST", "true").strip().lower() == "true"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
MAX_ROWS = int(os.getenv("MAX_ROWS", "500"))
QUERY_TIMEOUT_S = float(os.getenv("QUERY_TIMEOUT_S", "10"))
