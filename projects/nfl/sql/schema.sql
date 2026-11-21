CREATE TABLE dim_teams (team TEXT PRIMARY KEY NOT NULL CHECK (length(team) > 0));
CREATE TABLE fact_games (
    game_id TEXT PRIMARY KEY NOT NULL,
    season INTEGER NOT NULL,
    gameday TEXT NOT NULL,
    home_team TEXT NOT NULL REFERENCES dim_teams(team),
    away_team TEXT NOT NULL REFERENCES dim_teams(team),
    home_score INTEGER NOT NULL CHECK (home_score >= 0),
    away_score INTEGER NOT NULL CHECK (away_score >= 0),
    home_rest INTEGER NOT NULL CHECK (home_rest >= 0),
    away_rest INTEGER NOT NULL CHECK (away_rest >= 0),
    CHECK (home_team <> away_team)
);
CREATE INDEX idx_games_season_date ON fact_games(season, gameday);
-- Derive both team perspectives instead of storing redundant scores twice.
CREATE VIEW team_games AS
SELECT game_id, home_team AS team, away_team AS opponent, 1 AS is_home,
       home_score AS points_for, away_score AS points_against,
       home_rest - away_rest AS rest_advantage_days
FROM fact_games
UNION ALL
SELECT game_id, away_team, home_team, 0, away_score, home_score,
       away_rest - home_rest
FROM fact_games;
CREATE VIEW game_log AS
WITH perspectives AS (
 SELECT t.*,g.season,g.gameday,
        CASE WHEN t.is_home=1 THEN g.home_rest ELSE g.away_rest END AS source_rest_days
 FROM team_games t JOIN fact_games g USING(game_id)
), previous AS (
 SELECT *,LAG(gameday) OVER(PARTITION BY season,team ORDER BY gameday,game_id) AS previous_game_date
 FROM perspectives
)
SELECT *,points_for-points_against AS margin,
 CASE WHEN points_for>points_against THEN 'W' WHEN points_for<points_against THEN 'L' ELSE 'T' END AS result,
 CASE WHEN previous_game_date IS NOT NULL THEN CAST(julianday(gameday)-julianday(previous_game_date) AS INTEGER) END AS computed_rest_days,
 ROUND(AVG(points_for-points_against) OVER(PARTITION BY season,team ORDER BY gameday,game_id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS trailing_3_game_margin
FROM previous;
