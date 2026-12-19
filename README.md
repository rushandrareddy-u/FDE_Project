# Netflix Content Explorer (FDE Mini-Project)

Data pipeline + dashboard for the Kaggle **Netflix Movies and TV Shows** dataset (7,787 titles, data to early 2021).

**Stack:** Python, pandas, Matplotlib/Seaborn, SQLite, Flask, HTML/CSS/JS

## Project structure

```
netflix_project/
|-- app.py                  Flask backend (APIs + dashboard page)
|-- netflix.db              SQLite database (built by src/clean.py)
|-- requirements.txt, Procfile
|-- data/raw/netflix_titles.csv       original dataset
|-- data/clean/netflix_clean.csv      cleaned + encoded dataset
|-- data/clean/cleaning_report.json   what the cleaning step changed
|-- src/clean.py            cleaning, encoding, load into SQLite
|-- src/charts.py           6 Matplotlib/Seaborn charts -> static/charts/
|-- src/db.py               DB helpers + SQL file parser
|-- src/run_queries.py      runs all SQL queries in the terminal
|-- sql/queries.sql         10 SQL queries
|-- templates/index.html    dashboard page
|-- static/css, static/js   styling and frontend logic
```

## Run locally

```bash
pip install -r requirements.txt
python src/clean.py        # cleans data and builds netflix.db
python src/charts.py       # draws the charts
python src/run_queries.py  # (optional) prints the 10 SQL results
python app.py              # open http://127.0.0.1:5000
```

## Requirement checklist

| Requirement | Where |
|---|---|
| Data from Kaggle | `data/raw/netflix_titles.csv` |
| Missing values, duplicates, outliers, inconsistent data, encoding | `src/clean.py` |
| 4+ Matplotlib/Seaborn charts (we have 6) | `src/charts.py` |
| Cleaned data in SQLite + 5+ SQL queries (we have 10) | `netflix.db`, `sql/queries.sql` |
| Web interface showing charts, tables, insights | `templates/index.html`, `static/` |
| Backend: processing, DB connection, serving records | `app.py`, `src/db.py` |
| Charts shown in the interface, not only Colab | dashboard "Visualisations" section |

## Cleaning decisions

- **Missing values:** `director`, `cast`, `country` set to "Unknown" (a real category, 2,389 / 718 / 507 rows); `rating` filled with the most common rating for that type; 10 rows with no `date_added` dropped.
- **Duplicates:** checked by `show_id` and by title + type + release year; 1 removed.
- **Outliers:** movie running time flagged with the IQR rule (44 to 156 minutes fences, 337 flagged) and a winsorised column kept. Long-running TV shows are real, so seasons are left untouched.
- **Inconsistent data:** whitespace trimmed, country spellings unified, 14 rating labels grouped into 5 audience groups, multi-value `country` and `listed_in` split into their own tables.
- **Encoding:** `type` (binary), `audience` (ordinal), top 10 genres (multi-hot).

## Deploy (Render, free tier)

1. Push this folder to a GitHub repository.
2. On render.com create a **Web Service** from the repo.
3. Build command: `pip install -r requirements.txt`; start command: `gunicorn app:app`.
4. The app rebuilds the database and charts on first start if they are missing.

PythonAnywhere also works: upload the ZIP, create a virtualenv, install the requirements and point the WSGI file at `app.app`.

## Notes

- 2021 is a partial year in the dataset, so its low count is not a real drop.
- The dataset has no viewing or popularity numbers, so insights are about the catalogue, not what people watch.
