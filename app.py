"""Flask backend: reads SQLite, serves JSON APIs + the dashboard page.

Run locally:   python app.py          -> http://127.0.0.1:5000
Production:    gunicorn app:app
"""
import json
import os
import sys
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from db import ROOT, connect, load_queries, run_query  # noqa: E402

app = Flask(__name__)

# Build the database / charts on first start (useful on a fresh deploy).
if not (ROOT / "netflix.db").exists():
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "src" / "clean.py")], check=True)
    subprocess.run([sys.executable, str(ROOT / "src" / "charts.py")], check=True)

QUERIES = load_queries()
CHARTS = [
    {"file": "01_type_split.png", "title": "Movies vs TV Shows",
     "caption": "Movies make up roughly 7 in 10 titles on the platform."},
    {"file": "02_added_per_year.png", "title": "Titles added per year",
     "caption": "Additions climbed steeply until 2019, and 2020 slowed slightly."},
    {"file": "03_top_countries.png", "title": "Top countries",
     "caption": "The United States leads, with India second."},
    {"file": "04_top_genres.png", "title": "Top genres",
     "caption": "International movies and dramas dominate the catalogue."},
    {"file": "05_movie_duration.png", "title": "Movie running time",
     "caption": "Most movies run 85 to 115 minutes; IQR fences flag unusual lengths."},
    {"file": "06_audience_heatmap.png", "title": "Audience group",
     "caption": "Adult- and teen-rated content far outnumbers kids' content."},
]


@app.route("/")
def index():
    return render_template("index.html", charts=CHARTS)


@app.route("/api/summary")
def summary():
    _, rows = run_query(
        "SELECT COUNT(*), SUM(type='Movie'), SUM(type='TV Show'), "
        "MIN(year_added), MAX(release_year), ROUND(AVG(movie_minutes),0) FROM titles")
    total, movies, shows, first_year, latest_release, avg_min = rows[0]
    _, c = run_query("SELECT COUNT(DISTINCT country) FROM countries WHERE country <> 'Unknown'")
    _, g = run_query("SELECT COUNT(DISTINCT genre) FROM genres")
    return jsonify(total=total, movies=movies, tv_shows=shows, countries=c[0][0],
                   genres=g[0][0], avg_movie_minutes=avg_min)


@app.route("/api/cleaning-report")
def cleaning_report():
    path = ROOT / "data" / "clean" / "cleaning_report.json"
    return jsonify(json.loads(path.read_text()))


@app.route("/api/queries")
def list_queries():
    return jsonify([{k: q[k] for k in ("name", "title", "question")} for q in QUERIES.values()])


@app.route("/api/query/<name>")
def query(name):
    q = QUERIES.get(name)
    if not q:
        abort(404)
    cols, rows = run_query(q["sql"])
    return jsonify(title=q["title"], question=q["question"], sql=q["sql"],
                   columns=cols, rows=rows)


@app.route("/api/filters")
def filters():
    _, genres = run_query("SELECT genre FROM genres GROUP BY genre ORDER BY COUNT(*) DESC")
    _, countries = run_query(
        "SELECT country FROM countries WHERE country <> 'Unknown' "
        "GROUP BY country ORDER BY COUNT(*) DESC LIMIT 30")
    return jsonify(genres=[r[0] for r in genres], countries=[r[0] for r in countries])


@app.route("/api/titles")
def titles():
    """Searchable, filterable, paginated list of titles (parameterised SQL)."""
    search = request.args.get("q", "").strip()
    type_ = request.args.get("type", "")
    genre = request.args.get("genre", "")
    country = request.args.get("country", "")
    page = max(int(request.args.get("page", 1) or 1), 1)
    per_page = 12

    where, params = [], []
    if search:
        where.append("(t.title LIKE ? OR t.director LIKE ? OR t.cast LIKE ?)")
        params += [f"%{search}%"] * 3
    if type_ in ("Movie", "TV Show"):
        where.append("t.type = ?")
        params.append(type_)
    if genre:
        where.append("t.show_id IN (SELECT show_id FROM genres WHERE genre = ?)")
        params.append(genre)
    if country:
        where.append("t.show_id IN (SELECT show_id FROM countries WHERE country = ?)")
        params.append(country)
    clause = ("WHERE " + " AND ".join(where)) if where else ""

    _, total = run_query(f"SELECT COUNT(*) FROM titles t {clause}", params)
    cols, rows = run_query(
        f"SELECT t.title, t.type, t.primary_country, t.release_year, t.rating, "
        f"t.duration, t.listed_in FROM titles t {clause} "
        f"ORDER BY t.date_added DESC LIMIT ? OFFSET ?",
        params + [per_page, (page - 1) * per_page])
    return jsonify(total=total[0][0], page=page, per_page=per_page,
                   columns=cols, rows=rows)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
