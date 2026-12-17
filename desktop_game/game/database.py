import sqlite3
from pathlib import Path
from .config import DATA

DB_PATH = DATA / "void_breaker.sqlite3"

def connect():
    DATA.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS pilots (
            uid TEXT PRIMARY KEY, name TEXT NOT NULL, fire_up INTEGER NOT NULL DEFAULT 0,
            shield_up INTEGER NOT NULL DEFAULT 0, damage_up INTEGER NOT NULL DEFAULT 0,
            best_score INTEGER NOT NULL DEFAULT 0, runs INTEGER NOT NULL DEFAULT 0)""")
        db.execute("""CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT, name TEXT NOT NULL,
            score INTEGER NOT NULL, kills INTEGER NOT NULL, rounds INTEGER NOT NULL,
            duration INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")

def ensure_pilot(uid: str, default_name="VOID RIDER"):
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO pilots(uid,name) VALUES(?,?)", (uid, default_name))
        row = db.execute("SELECT * FROM pilots WHERE uid=?", (uid,)).fetchone()
        return dict(row)

def rename_pilot(uid: str, name: str):
    name = name.strip()[:18]
    if not name: return
    with connect() as db:
        db.execute("UPDATE pilots SET name=? WHERE uid=?", (name, uid))

def get_pilot(uid: str):
    with connect() as db:
        row = db.execute("SELECT * FROM pilots WHERE uid=?", (uid,)).fetchone()
        return dict(row) if row else None

def grant_score_upgrades(uid: str, score: int):
    """Registered pilots earn capped, modest permanent bonuses at score milestones."""
    if not uid: return
    level = min(3, max(0, score // 500))
    with connect() as db:
        db.execute("UPDATE pilots SET fire_up=MAX(fire_up,?), shield_up=MAX(shield_up,?), damage_up=MAX(damage_up,?) WHERE uid=?",
                   (level, level, level, uid))

def save_run(uid, name, score, kills, rounds, duration):
    with connect() as db:
        db.execute("INSERT INTO runs(uid,name,score,kills,rounds,duration) VALUES(?,?,?,?,?,?)", (uid,name,score,kills,rounds,duration))
        if uid:
            db.execute("UPDATE pilots SET best_score=MAX(best_score,?), runs=runs+1 WHERE uid=?", (score,uid))

def leaderboard(limit=12):
    with connect() as db:
        return [dict(r) for r in db.execute("""SELECT name, MAX(score) AS best_score, MAX(kills) AS best_kills
            FROM runs GROUP BY COALESCE(uid,name), name ORDER BY best_score DESC LIMIT ?""", (limit,)).fetchall()]
