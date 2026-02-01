from __future__ import annotations

from pathlib import Path
import sqlite3
import json
import re
from datetime import datetime
import pandas as pd



PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "pcmon.db"
CSV_PATH_DEFAULT = PROJECT_DIR / "hwinfo" / "cpu.csv"

CPU_TEMP_CANDIDATES = [
    r"CPU \(Tctl/Tdie\)",
]

TIME_CANDIDATES = [
    r"Date\/Time",
    r"Date\/Time \(.*\)",
    r"Time",
    r"Timestamp",
]

def _find_first_matching_column(columns: list[str], patterns: list[str]) -> str | None:
    for pat in patterns:
        rx = re.compile(pat, re.IGNORECASE)
        for col in columns:
            if rx.search(col):
                return col
    return None

# TODO: FIX IMPORTAÇÃO DO CSV
def _read_hwinfo_csv(csv_path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(csv_path, sep=None, engine="python", encoding="cp1252", on_bad_lines="skip")
    except UnicodeDecodeError:
        return pd.read_csv(csv_path, sep=None, engine="python", encoding="latin1", on_bad_lines="skip")

def _parse_ts(value: str) -> str:
    v = str(value).strip()

    for fmt in ("%Y-%m-%d %H:%M:%S", "%d.%m.%Y %H:%M:%S", "%d/%m/%Y %H:%M:%S"):
        try:
            dt = datetime.strptime(v, fmt)
            return dt.isoformat(timespec="seconds")
        except ValueError:
            pass

    try:
        dt = datetime.strptime(v, fmt)
        return dt.isoformat(timespec="seconds")
    except ValueError:
        raise ValueError(f"err timestamp: {v!r}")
    
def _parse_temp(value) -> float | None:
    if pd.isna(value):
        return None
    
    s = str(value).strip()
    s = s.replace("°", "").replace("C", "").replace(",", ".")

    try:
        return float(s)
    except ValueError:
        return None
    
def import_cpu_temp(csv_path: Path, db_path: Path) -> int:
    if not csv_path.exists():
        raise FileNotFoundError(f"csv não encontrado {csv_path}")
    
    data_frame = _read_hwinfo_csv(csv_path)
    cols = [c.strip() for c in data_frame.columns.tolist()]

    time_col = _find_first_matching_column(cols, TIME_CANDIDATES)
    temp_col = _find_first_matching_column(cols, CPU_TEMP_CANDIDATES)

    if not time_col:
        raise RuntimeError("col tempo not found")
    
    if not temp_col:
        raise RuntimeError("col temperatura not found")
    
    inserted = 0

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as db:
        db_cursor = db.cursor()

        # le arquivo csv
        for _, row in data_frame.iterrows():
            ts_raw = row.get(time_col)
            temp_raw = row.get(temp_col)

            try:
                ts = _parse_ts(ts_raw)
            except Exception:
                continue

            temp_c = _parse_temp(temp_raw)
            if temp_c is None:
                continue

            db_cursor.execute(
                "INSERT OR IGNORE INTO cpu_temp_readings (ts, temp_c) VALUES (?, ?)",
                (ts, temp_c)
            )

            if db_cursor.rowcount == 1:
                inserted += 1
        
        db.commit()

    print(f"NEW: {inserted}")
    
    return inserted

if __name__ == "__main__":
    import_cpu_temp(CSV_PATH_DEFAULT, DB_PATH)