import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "aeronexis.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone TEXT NOT NULL,
            pm25 REAL NOT NULL,
            pm10 REAL NOT NULL,
            no2 REAL NOT NULL,
            co REAL NOT NULL,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            wind_speed REAL NOT NULL,
            traffic_index REAL NOT NULL,
            construction_index REAL NOT NULL,
            industrial_index REAL NOT NULL,
            created_at TEXT NOT NULL,
            is_demo INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS interventions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone TEXT NOT NULL,
            action TEXT NOT NULL,
            priority TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Planned',
            before_pm25 REAL,
            after_pm25 REAL,
            created_at TEXT NOT NULL,
            completed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone TEXT NOT NULL,
            severity TEXT NOT NULL,
            title TEXT NOT NULL,
            detail TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL
        );
        """)
        count = db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
        if count == 0:
            from aerono.demo_data import seed_database
            seed_database(db)

def rows(query, params=()):
    with connect() as db:
        return [dict(r) for r in db.execute(query, params).fetchall()]

def one(query, params=()):
    with connect() as db:
        r = db.execute(query, params).fetchone()
        return dict(r) if r else None

def execute(query, params=()):
    with connect() as db:
        cur = db.execute(query, params)
        db.commit()
        return cur.lastrowid

def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
