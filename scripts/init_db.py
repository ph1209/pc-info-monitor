from pathlib import Path
import sqlite3
DB_PATH = Path("data/pcmon.db")

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS cpu_temp_readings (
    ts TEXT NOT NULL,
    temp_c REAL NOT NULL,
    PRIMARY KEY (ts)
);

CREATE INDEX IF NOT EXISTS idx_cpu_temp_ts ON cpu_temp_readings (ts);
"""

def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    
    print(f"Banco inicalizando em: {DB_PATH.resolve()}")

if __name__ == "__main__":
    main()