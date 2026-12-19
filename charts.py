"""Step 3 - Matplotlib / Seaborn visualisations, read from SQLite.

Run from the project root:  python src/charts.py
Saves PNGs to static/charts/ - the Flask dashboard serves them.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from db import ROOT, connect  # noqa: E402

OUT = ROOT / "static" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

RED, DARK, GREY = "#E50914", "#221F1F", "#8C8C8C"
sns.set_theme(style="whitegrid", rc={
    "axes.edgecolor": "#DDD", "axes.titleweight": "bold", "axes.titlesize": 14,
    "figure.dpi": 110, "savefig.bbox": "tight",
})

con = connect()
titles = pd.read_sql("SELECT * FROM titles", con)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", facecolor="white")
    plt.close(fig)
    print("saved", name)


# 1. Movies vs TV shows (donut) ------------------------------------------------
counts = titles["type"].value_counts()
fig, ax = plt.subplots(figsize=(5.5, 5))
_, _, autotexts = ax.pie(counts, labels=counts.index, autopct="%1.1f%%", startangle=90,
                         colors=[RED, DARK], pctdistance=0.79,
                         wedgeprops=dict(width=0.42, edgecolor="white"),
                         textprops=dict(color="#222", fontsize=11))
for t in autotexts:
    t.set_color("white")
    t.set_fontweight("bold")
ax.set_title("Movies vs TV Shows")
save(fig, "01_type_split")

# 2. Content added per year, stacked by type -----------------------------------
yearly = (titles[titles["year_added"] >= 2012]
          .groupby(["year_added", "type"]).size().unstack(fill_value=0))
fig, ax = plt.subplots(figsize=(8, 4.5))
yearly.plot(kind="bar", stacked=True, color={"Movie": RED, "TV Show": DARK}, ax=ax, width=0.8)
ax.set_title("Titles added to Netflix per year")
ax.set_xlabel("Year added")
ax.set_ylabel("Number of titles")
ax.legend(title="")
plt.setp(ax.get_xticklabels(), rotation=0)
ax.set_xlim(-0.6, 11.6)
ax.set_ylim(0, 2500)
ax.annotate("2021 = partial year\n(data ends early 2021)", xy=(9.3, 130), xytext=(10.4, 700),
            fontsize=9, color=GREY, ha="center", arrowprops=dict(arrowstyle="->", color=GREY))
save(fig, "02_added_per_year")

# 3. Top 10 countries ----------------------------------------------------------
top_c = pd.read_sql(
    "SELECT country, COUNT(*) AS titles FROM countries WHERE country <> 'Unknown' "
    "GROUP BY country ORDER BY titles DESC LIMIT 10", con)
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.barplot(data=top_c, y="country", x="titles", color=RED, ax=ax)
for i, v in enumerate(top_c["titles"]):
    ax.text(v + 20, i, f"{v:,}", va="center", fontsize=9)
ax.set_title("Top 10 content-producing countries")
ax.set_xlabel("Number of titles")
ax.set_ylabel("")
save(fig, "03_top_countries")

# 4. Top 10 genres, split by type ----------------------------------------------
top_g = pd.read_sql(
    "SELECT g.genre, t.type, COUNT(*) AS titles FROM genres g "
    "JOIN titles t ON t.show_id = g.show_id GROUP BY g.genre, t.type", con)
order = top_g.groupby("genre")["titles"].sum().nlargest(10).index
top_g = top_g[top_g["genre"].isin(order)]
fig, ax = plt.subplots(figsize=(8, 5))
sns.barplot(data=top_g, y="genre", x="titles", hue="type", order=order,
            palette={"Movie": RED, "TV Show": DARK}, ax=ax)
ax.set_title("Top 10 genres")
ax.set_xlabel("Number of titles")
ax.set_ylabel("")
ax.legend(title="")
save(fig, "04_top_genres")

# 5. Movie duration distribution (with outlier fences) -------------------------
movies = titles[titles["type"] == "Movie"]
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.histplot(movies["movie_minutes"], bins=40, color=RED, edgecolor="white", ax=ax)
for x, lab, ha, dx in [(44, "lower fence", "right", -3), (156, "upper fence", "left", 3)]:
    ax.axvline(x, color=DARK, ls="--", lw=1)
    ax.text(x + dx, ax.get_ylim()[1] * 0.92, f"{lab}\n({x} min)", fontsize=8, color=DARK, ha=ha)
ax.set_title("Movie running time (IQR outlier fences)")
ax.set_xlabel("Minutes")
ax.set_ylabel("Number of movies")
save(fig, "05_movie_duration")

# 6. Audience group by type (heatmap) ------------------------------------------
aud = pd.crosstab(titles["audience"], titles["type"])
aud = aud.loc[["Kids", "Older Kids", "Teens", "Adults", "Not Rated"]]
fig, ax = plt.subplots(figsize=(5.5, 4.5))
sns.heatmap(aud, annot=True, fmt="d", cmap=sns.light_palette(RED, as_cmap=True),
            cbar=False, linewidths=1, ax=ax)
ax.set_title("Audience group by content type")
ax.set_xlabel("")
ax.set_ylabel("")
save(fig, "06_audience_heatmap")

con.close()
