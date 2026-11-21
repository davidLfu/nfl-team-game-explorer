SELECT t.team, COUNT(*) AS games,
       SUM(CASE WHEN g.points_for > g.points_against THEN 1 ELSE 0 END) AS wins,
       SUM(CASE WHEN g.points_for = g.points_against THEN 1 ELSE 0 END) AS ties,
       SUM(g.points_for) AS points_for, SUM(g.points_against) AS points_against,
       SUM(g.points_for - g.points_against) AS point_differential
FROM dim_teams t JOIN team_games g ON t.team = g.team
GROUP BY t.team ORDER BY wins DESC, point_differential DESC, t.team;
