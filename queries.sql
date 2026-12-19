-- Netflix mini-project: SQL insights (SQLite)
-- Format: "-- name:", "-- title:", "-- question:" comment lines, then one statement ending in ';'
-- The Flask backend parses this file and serves each query at /api/query/<name>.

-- name: content_by_type
-- title: Movies vs TV Shows
-- question: How is the catalogue split between movies and TV shows?
SELECT type,
       COUNT(*) AS total_titles,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM titles), 1) AS percent_share
FROM titles
GROUP BY type
ORDER BY total_titles DESC;

-- name: additions_per_year
-- title: Titles added per year
-- question: In which years did Netflix add the most content, split by type?
SELECT year_added,
       SUM(CASE WHEN type = 'Movie'   THEN 1 ELSE 0 END) AS movies,
       SUM(CASE WHEN type = 'TV Show' THEN 1 ELSE 0 END) AS tv_shows,
       COUNT(*) AS total
FROM titles
WHERE year_added >= 2012
GROUP BY year_added
ORDER BY year_added;

-- name: top_countries
-- title: Top 10 content-producing countries
-- question: Which countries contribute the most titles (counting co-productions)?
SELECT c.country,
       COUNT(*) AS titles
FROM countries c
WHERE c.country <> 'Unknown'
GROUP BY c.country
ORDER BY titles DESC
LIMIT 10;

-- name: top_genres
-- title: Most common genres
-- question: Which genres dominate the catalogue?
SELECT g.genre,
       COUNT(*) AS titles,
       SUM(CASE WHEN t.type = 'Movie' THEN 1 ELSE 0 END) AS movies,
       SUM(CASE WHEN t.type = 'TV Show' THEN 1 ELSE 0 END) AS tv_shows
FROM genres g
JOIN titles t ON t.show_id = g.show_id
GROUP BY g.genre
ORDER BY titles DESC
LIMIT 10;

-- name: audience_by_type
-- title: Audience group by content type
-- question: Is Netflix content mainly aimed at adults, teens or kids?
SELECT audience,
       SUM(CASE WHEN type = 'Movie'   THEN 1 ELSE 0 END) AS movies,
       SUM(CASE WHEN type = 'TV Show' THEN 1 ELSE 0 END) AS tv_shows,
       COUNT(*) AS total
FROM titles
GROUP BY audience
ORDER BY total DESC;

-- name: avg_movie_length_by_decade
-- title: Average movie length by release decade
-- question: Have movies on Netflix become shorter or longer over time?
SELECT (release_year / 10) * 10 AS decade,
       COUNT(*) AS movies,
       ROUND(AVG(movie_minutes), 1) AS avg_minutes
FROM titles
WHERE type = 'Movie' AND release_year >= 1950
GROUP BY decade
ORDER BY decade;

-- name: busiest_months
-- title: Busiest months for new additions
-- question: In which month does Netflix add the most titles?
SELECT month_name,
       month_added,
       COUNT(*) AS titles_added
FROM titles
GROUP BY month_added, month_name
ORDER BY titles_added DESC;

-- name: top_directors
-- title: Most prolific directors
-- question: Which directors have the most titles on Netflix?
SELECT director,
       COUNT(*) AS titles
FROM titles
WHERE director <> 'Unknown' AND director NOT LIKE '%,%'
GROUP BY director
HAVING COUNT(*) >= 2
ORDER BY titles DESC, director
LIMIT 10;

-- name: fastest_to_netflix
-- title: Lag between release and arrival on Netflix
-- question: How long after release do titles appear on Netflix, by type?
SELECT type,
       ROUND(AVG(years_to_netflix), 1) AS avg_years_lag,
       MAX(years_to_netflix) AS max_years_lag,
       SUM(CASE WHEN years_to_netflix = 0 THEN 1 ELSE 0 END) AS added_same_year
FROM titles
GROUP BY type;

-- name: india_catalogue
-- title: India: genres in the catalogue
-- question: What genres are most common in titles produced in India?
SELECT g.genre,
       COUNT(*) AS titles
FROM genres g
JOIN countries c ON c.show_id = g.show_id
WHERE c.country = 'India'
GROUP BY g.genre
ORDER BY titles DESC
LIMIT 8;
