"""Turn an uploaded CSV/Excel file into clean, typed DuckDB tables."""
import io
import re
from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd

from app.config import DATE_DAYFIRST

# "NA" is deliberately absent: it can mean North America or Namibia.
NULL_TOKENS = {"", "n/a", "null", "none", "nan", "-"}

NUMBER = re.compile(
    r"^[+-]?[₹$€£]?\s?"
    r"(\d+|\d{1,3}(,\d{3})+|\d{1,2}(,\d{2})*,\d{3})"  # plain, 1,000,000 or 10,00,000
    r"(\.\d+)?$"
)
ISO_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S"]
NAMED_FORMATS = ["%d %b %Y", "%d-%b-%Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y"]
DAY_FIRST = ["%d/%m/%Y", "%d-%m-%Y"]
MONTH_FIRST = ["%m/%d/%Y", "%m-%d-%Y"]


class LoadError(Exception):
    """An error whose message is safe to show to the user."""


def clean_names(names) -> list[str]:
    result, seen = [], set()
    for i, raw in enumerate(names, start=1):
        base = re.sub(r"[^\w]+", "_", str(raw).strip().lower()).strip("_") or f"column_{i}"
        if base[0].isdigit():
            base = f"c_{base}"
        name, n = base, 1
        while name in seen:
            name, n = f"{base}_{n}", n + 1
        seen.add(name)
        result.append(name)
    return result


def parse_date(text: str, formats: list[str]):
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    return None


def convert_dates(values: pd.Series, name: str, warnings: list[str]):
    """Return a date column, or None if not every value is a readable date."""
    common = ISO_FORMATS + NAMED_FORMATS
    by_day = [parse_date(v, common + DAY_FIRST) for v in values]
    by_month = [parse_date(v, common + MONTH_FIRST) for v in values]
    day_ok, month_ok = None not in by_day, None not in by_month

    if day_ok and month_ok:
        if by_day != by_month:
            order = "day/month" if DATE_DAYFIRST else "month/day"
            warnings.append(f"'{name}': ambiguous dates, read as {order}.")
        parsed = by_day if DATE_DAYFIRST else by_month
    elif day_ok or month_ok:
        parsed = by_day if day_ok else by_month
    else:
        return None

    has_time = any(d.time() != datetime.min.time() for d in parsed)
    return pd.Series(
        parsed if has_time else [d.date() for d in parsed],
        index=values.index, dtype=object,
    )


def convert_column(col: pd.Series, name: str, warnings: list[str]) -> pd.Series:
    """Change type only if EVERY non-missing value fits, so no data is lost."""
    text = col.fillna("").astype(str).str.strip()
    text = text[~text.str.lower().isin(NULL_TOKENS)]
    full = pd.Series(None, index=col.index, dtype=object)
    if text.empty:
        return full.astype("string")

    is_number = text.map(lambda v: bool(NUMBER.match(v)))
    # Leading zeros (PIN codes, IDs) and very long digit strings must stay text.
    is_code = text.str.match(r"^0\d").any() or text.str.len().max() > 18
    if is_number.all() and not is_code:
        digits = text.str.replace(r"[₹$€£,\s]", "", regex=True)
        numbers = pd.to_numeric(digits)
        if not digits.str.contains(".", regex=False).any():
            numbers = numbers.astype("Int64")
        return numbers.reindex(col.index)

    # Dates may start with a zero (03/04/2025), so the code check must not apply to them.
    dates = convert_dates(text, name, warnings)
    if dates is not None:
        full.loc[dates.index] = dates
        return full

    if not is_code and is_number.mean() >= 0.8:
        bad = ", ".join(text[~is_number].unique()[:3])
        warnings.append(f"'{name}': kept as text because of values like {bad}.")

    full.loc[text.index] = text
    return full.astype("string")


def read_file(filename: str, content: bytes) -> dict[str, pd.DataFrame]:
    """Read every cell as text; type detection happens in one place afterwards."""
    suffix = Path(filename).suffix.lower()
    options = {"dtype": str, "keep_default_na": False}
    if suffix not in {".csv", ".xlsx"}:
        raise LoadError("Please upload a .csv or .xlsx file.")
    try:
        if suffix == ".xlsx":
            return pd.read_excel(io.BytesIO(content), sheet_name=None, **options)
        try:
            frame = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig", **options)
        except UnicodeDecodeError:
            frame = pd.read_csv(io.BytesIO(content), encoding="cp1252", **options)
        return {Path(filename).stem: frame}
    except Exception as exc:
        raise LoadError("Could not read the file. Check that it is a valid CSV or Excel file.") from exc


def load_into_duckdb(filename: str, content: bytes, db_path: Path) -> list[str]:
    frames = {k: v for k, v in read_file(filename, content).items() if len(v.columns) and len(v)}
    if not frames:
        raise LoadError("The file has no data rows.")

    warnings: list[str] = []
    with duckdb.connect(str(db_path)) as con:
        for table, raw in zip(clean_names(frames), frames.values()):
            raw.columns = clean_names(raw.columns)
            clean = pd.DataFrame(
                {c: convert_column(raw[c], f"{table}.{c}", warnings) for c in raw.columns}
            )
            con.register("incoming", clean)
            con.execute(f'CREATE TABLE "{table}" AS SELECT * FROM incoming')
            con.unregister("incoming")
    return warnings
