SELECT * FROM game_log
WHERE (:team IS NULL OR team=:team) AND (:game IS NULL OR game_id=:game)
ORDER BY gameday,game_id,is_home DESC;
