import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
DATE_DAYFIRST = os.getenv("DATE_DAYFIRST", "true").strip().lower() == "true"
