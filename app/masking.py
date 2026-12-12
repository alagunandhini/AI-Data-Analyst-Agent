"""Hide personal data in sample rows before they are sent to the LLM."""
import re

SENSITIVE = re.compile(r"(^|_)(name|email|phone|mobile|address|aadhaar|pan|comment|notes?)(_|$)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+?\d[\d\s-]{8,}\d")


def mask_value(column: str, value):
    if value is None:
        return None
    if SENSITIVE.search(column):
        return "<email>" if "email" in column else "<hidden>"
    if isinstance(value, str):
        return PHONE.sub("<phone>", EMAIL.sub("<email>", value))
    return value


def mask_rows(rows: list[dict]) -> list[dict]:
    return [{c: mask_value(c, v) for c, v in row.items()} for row in rows]
