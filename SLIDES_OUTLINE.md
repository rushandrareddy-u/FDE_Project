# Slide outline (10 slides)

1. **Title:** Netflix Content Explorer, team name, 4 member names, FDE mini-project.
2. **Objectives:** understand what Netflix's catalogue contains, how it grew, where it comes from and who it targets; build an end-to-end pipeline from raw data to a web dashboard.
3. **Dataset:** Kaggle "Netflix Movies and TV Shows", 7,787 rows, 12 columns (type, title, director, cast, country, date_added, release_year, rating, duration, listed_in, description). Covers titles to early 2021.
4. **Methodology:** diagram: raw CSV -> pandas cleaning -> SQLite -> SQL queries -> Matplotlib/Seaborn charts -> Flask API -> web dashboard.
5. **Data cleaning:** missing values (director 2,389, cast 718, country 507, date 10, rating 7), 1 duplicate, IQR outliers (337 movies), inconsistent ratings and countries, encoding (binary, ordinal, multi-hot). Include a before/after table.
6. **Database and SQL:** tables `titles`, `genres`, `countries`; show 2 or 3 of the 10 queries and their results (screenshot from the dashboard).
7. **Visualisations (1/2):** titles added per year; movies vs TV shows; top countries.
8. **Visualisations (2/2):** top genres; movie running time with outlier fences; audience heatmap.
9. **Implementation:** Flask endpoints (`/api/summary`, `/api/query/<name>`, `/api/titles`), dashboard screenshots, deployed URL, who built which part.
10. **Outcomes and limits:**
    - 69% of titles are movies; US leads (3,291 titles), India second (990).
    - Additions peaked in 2019; December is the busiest month.
    - Adult/teen content dominates; movies get shorter over the decades (about 107 min in the 1950s to about 90 in the 2020s).
    - Limits: no viewership data, data stops in early 2021. Next steps: add ratings data, a recommender.
