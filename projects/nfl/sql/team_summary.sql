SELECT season,team,COUNT(*) AS games,
 SUM(CASE WHEN result='W' THEN 1 ELSE 0 END) AS wins,
 SUM(CASE WHEN result='L' THEN 1 ELSE 0 END) AS losses,
 SUM(CASE WHEN result='T' THEN 1 ELSE 0 END) AS ties,
 ROUND(AVG(points_for),2) AS points_per_game,
 ROUND(AVG(points_against),2) AS conceded_per_game,
 SUM(margin) AS point_differential,
 SUM(CASE WHEN computed_rest_days IS NOT NULL AND source_rest_days<>computed_rest_days THEN 1 ELSE 0 END) AS rest_mismatches
FROM game_log WHERE (:team IS NULL OR team=:team)
GROUP BY season,team ORDER BY wins DESC,point_differential DESC,team;
