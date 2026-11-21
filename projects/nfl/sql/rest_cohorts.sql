-- Home rows only: one observation per game, not two team observations.
WITH labeled AS (
    SELECT CASE WHEN rest_advantage_days > 0 THEN 'more_rest'
                WHEN rest_advantage_days < 0 THEN 'less_rest'
                ELSE 'equal_rest' END AS home_rest_cohort,
           points_for, points_against
    FROM team_games
    WHERE is_home = 1
), cohorts AS (
    SELECT home_rest_cohort, COUNT(*) AS games,
           SUM(CASE WHEN points_for > points_against THEN 1 ELSE 0 END) AS home_wins,
           SUM(CASE WHEN points_for = points_against THEN 1 ELSE 0 END) AS ties
    FROM labeled GROUP BY home_rest_cohort
)
SELECT *, games - ties AS decisive_games,
       ROUND(1.0 * home_wins / NULLIF(games - ties, 0), 4) AS home_win_rate
FROM cohorts ORDER BY home_rest_cohort;
