"""Database helpers shared by the backend and the scripts."""
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "netflix.db"
SQL_FILE = ROOT / "sql" / "queries.sql"


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def load_queries():
    """Parse sql/queries.sql into {name: {title, question, sql}}."""
    text = SQL_FILE.read_text()
    queries = {}
    for block in re.split(r"(?m)^-- name:", text)[1:]:
        lines = block.strip().splitlines()
        name = lines[0].strip()
        meta, sql_lines = {}, []
        for line in lines[1:]:
            m = re.match(r"-- (title|question):\s*(.*)", line)
            if m:
                meta[m.group(1)] = m.group(2).strip()
            elif not line.startswith("--"):
                sql_lines.append(line)
        queries[name] = {
            "name": name,
            "title": meta.get("title", name),
            "question": meta.get("question", ""),
            "sql": "\n".join(sql_lines).strip().rstrip(";"),
        }
    return queries


def run_query(sql, params=()):
    con = connect()
    try:
        cur = con.execute(sql, params)
        cols = [c[0] for c in cur.description]
        rows = [list(r) for r in cur.fetchall()]
        return cols, rows
    finally:
        con.close()
