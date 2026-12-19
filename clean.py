"""Step 1 - Data cleaning + encoding + load into SQLite.

Run from the project root:  python src/clean.py
Input : data/raw/netflix_titles.csv   (Kaggle "Netflix Movies and TV Shows")
Output: data/clean/netflix_clean.csv, data/clean/cleaning_report.json, netflix.db
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "netflix_titles.csv"
CLEAN_DIR = ROOT / "data" / "clean"
DB_PATH = ROOT / "netflix.db"

report = {}

df = pd.read_csv(RAW)
report["rows_raw"] = len(df)
report["missing_raw"] = {k: int(v) for k, v in df.isna().sum().items() if v}

# ---------------------------------------------------------------- 1. consistency
# Trim whitespace in all text columns.
for col in df.columns[df.dtypes.apply(lambda t: not pd.api.types.is_numeric_dtype(t))]:
    df[col] = df[col].str.strip()

# Some rows store the running time in the `rating` column - move it back.
misplaced = df["rating"].fillna("").str.contains("min", case=False)
report["rating_duration_swaps"] = int(misplaced.sum())
df.loc[misplaced, "duration"] = df.loc[misplaced, "rating"]
df.loc[misplaced, "rating"] = np.nan

# ---------------------------------------------------------------- 2. duplicates
before = len(df)
df = df.drop_duplicates(subset="show_id")
df = df.drop_duplicates(subset=["title", "type", "release_year"])
report["duplicates_removed"] = before - len(df)

# ---------------------------------------------------------------- 3. missing values
# Text fields where "unknown" is a legitimate category.
for col in ["director", "cast", "country"]:
    df[col] = df[col].fillna("Unknown")

# Rating: fill with the most common rating of the same type (Movie / TV Show).
mode_by_type = df.groupby("type")["rating"].agg(lambda s: s.mode().iat[0])
df["rating"] = df["rating"].fillna(df["type"].map(mode_by_type))

# date_added: cannot be guessed reliably -> drop the handful of rows.
df["date_added"] = pd.to_datetime(df["date_added"], format="%B %d, %Y", errors="coerce")
report["rows_dropped_no_date"] = int(df["date_added"].isna().sum())
df = df.dropna(subset=["date_added"]).copy()

df["year_added"] = df["date_added"].dt.year.astype(int)
df["month_added"] = df["date_added"].dt.month.astype(int)
df["month_name"] = df["date_added"].dt.month_name()

# ---------------------------------------------------------------- 4. feature extraction
num = df["duration"].str.extract(r"(\d+)")[0].astype(float)
df["duration_value"] = num
df["duration_unit"] = np.where(df["type"] == "Movie", "min", "seasons")
df["movie_minutes"] = np.where(df["type"] == "Movie", num, np.nan)
df["seasons"] = np.where(df["type"] == "TV Show", num, np.nan)

df["primary_country"] = df["country"].str.split(",").str[0].str.strip().replace("", "Unknown")
# Inconsistent spellings
df["primary_country"] = df["primary_country"].replace(
    {"United States of America": "United States", "UK": "United Kingdom"}
)
df["primary_genre"] = df["listed_in"].str.split(",").str[0].str.strip()
df["director_count"] = df["director"].apply(lambda s: 0 if s == "Unknown" else s.count(",") + 1)
df["cast_count"] = df["cast"].apply(lambda s: 0 if s == "Unknown" else s.count(",") + 1)
df["years_to_netflix"] = (df["year_added"] - df["release_year"]).clip(lower=0)

# Collapse ~14 rating labels into 4 audience groups (fixes inconsistent labelling
# between TV and movie rating systems).
audience = {
    "TV-Y": "Kids", "TV-Y7": "Kids", "TV-Y7-FV": "Kids", "TV-G": "Kids", "G": "Kids",
    "PG": "Older Kids", "TV-PG": "Older Kids",
    "PG-13": "Teens", "TV-14": "Teens",
    "R": "Adults", "TV-MA": "Adults", "NC-17": "Adults",
    "NR": "Not Rated", "UR": "Not Rated",
}
df["audience"] = df["rating"].map(audience).fillna("Not Rated")

# ---------------------------------------------------------------- 5. outliers (IQR)
m = df["movie_minutes"].dropna()
q1, q3 = m.quantile([0.25, 0.75])
iqr = q3 - q1
lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
df["is_duration_outlier"] = ((df["movie_minutes"] < lo) | (df["movie_minutes"] > hi)).astype(int)
df["movie_minutes_capped"] = df["movie_minutes"].clip(lower=max(lo, 0), upper=hi)  # winsorised copy
report["movie_duration_iqr"] = {
    "q1": q1, "q3": q3, "lower_fence": lo, "upper_fence": hi,
    "outliers_flagged": int(df["is_duration_outlier"].sum()),
}

s = df["seasons"].dropna()
sq1, sq3 = s.quantile([0.25, 0.75])
report["tv_seasons_max"] = float(s.max())  # long-running shows are real, so kept as is

# ---------------------------------------------------------------- 6. encoding
df["type_encoded"] = (df["type"] == "Movie").astype(int)  # Movie=1, TV Show=0
audience_order = {"Not Rated": 0, "Kids": 1, "Older Kids": 2, "Teens": 3, "Adults": 4}
df["audience_encoded"] = df["audience"].map(audience_order)  # ordinal

# multi-hot encoding of the 10 most common genres
genre_lists = df["listed_in"].str.split(",").apply(lambda xs: [x.strip() for x in xs])
top_genres = pd.Series([g for xs in genre_lists for g in xs]).value_counts().head(10).index
for g in top_genres:
    col = "genre_" + g.lower().replace(" & ", "_").replace(" ", "_").replace("'", "")
    df[col] = genre_lists.apply(lambda xs, g=g: int(g in xs))

# ---------------------------------------------------------------- 7. save
df = df.reset_index(drop=True)
report["rows_clean"] = len(df)
report["missing_clean"] = int(df.drop(columns=["movie_minutes", "seasons", "movie_minutes_capped"]).isna().sum().sum())

CLEAN_DIR.mkdir(parents=True, exist_ok=True)
df.to_csv(CLEAN_DIR / "netflix_clean.csv", index=False)
(CLEAN_DIR / "cleaning_report.json").write_text(json.dumps(report, indent=2, default=float))

# ---------------------------------------------------------------- 8. SQLite
if DB_PATH.exists():
    DB_PATH.unlink()
con = sqlite3.connect(DB_PATH)

titles = df.drop(columns=[c for c in df.columns if c.startswith("genre_")]).copy()
titles["date_added"] = titles["date_added"].dt.strftime("%Y-%m-%d")
titles.to_sql("titles", con, index=False)

genres = (
    pd.DataFrame({"show_id": df["show_id"], "genre": genre_lists})
    .explode("genre")
    .drop_duplicates()
)
genres.to_sql("genres", con, index=False)

countries = (
    pd.DataFrame({"show_id": df["show_id"], "country": df["country"].str.split(",")})
    .explode("country")
    .assign(country=lambda d: d["country"].str.strip())
    .query("country != ''")
    .drop_duplicates()
)
countries.to_sql("countries", con, index=False)

con.execute("CREATE INDEX idx_titles_type ON titles(type)")
con.execute("CREATE INDEX idx_titles_year ON titles(year_added)")
con.execute("CREATE INDEX idx_genres_genre ON genres(genre)")
con.execute("CREATE INDEX idx_countries_country ON countries(country)")
con.commit()
con.close()

print(json.dumps(report, indent=2, default=float))
print(f"\nSaved {len(df)} rows -> {CLEAN_DIR / 'netflix_clean.csv'} and {DB_PATH.name}")
