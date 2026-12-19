"""Execute every query in sql/queries.sql and print the results.

Run from the project root:  python src/run_queries.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from db import load_queries, run_query  # noqa: E402

for q in load_queries().values():
    cols, rows = run_query(q["sql"])
    print(f"\n=== {q['title']} ===\n{q['question']}")
    print(" | ".join(cols))
    for r in rows:
        print(" | ".join(str(v) for v in r))
