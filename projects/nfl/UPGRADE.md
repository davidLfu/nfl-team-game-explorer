# NFL design notes

This file keeps its original name so existing links continue to work. It describes the current standalone project. See [the walkthrough](../../docs/walkthrough.md) for setup.

# Trace a game through the pipeline
## 3. Changing the meaning of a row

Read projects/nfl/pipeline.py first, especially validate, run and check_transformations. validate checks required fields, the requested season and scope, dates, nonnegative scores and rest values. Missing scores are rejected rather than interpreted as a zero-point performance.

Out-of-scope records also appear in the rejection counts. In the default example, the 13 excluded postseason games are intentionally outside the analysis, not necessarily corrupt source records. Always read the reason rather than treating every rejected row as a data error.

### A small example

Suppose Team A hosts Team B, wins 24-17, and has seven days of rest while B has six. This is an illustrative game, not one of the reported results.

The game row stores home_team=A, away_team=B, home_score=24 and away_score=17. The A perspective has opponent B, points_for 24, points_against 17, margin +7 and rest_advantage_days +1. The B perspective has opponent A, points_for 17, points_against 24, margin -7 and rest_advantage_days -1.

A game is identified by game_id. A team perspective needs both game_id and team. Counting team perspectives as games would double the season total. Likewise, counting both perspectives as independent observations in a game-level rest study would count the same contest twice.

### Why Python and SQL both create perspectives

Python produces a team-game CSV and checks it against the source. SQLite stores the original game once in fact_games, with team labels in dim_teams. The team_games SQL view uses UNION ALL to expose the home and away perspectives. A view is a saved query, not another stored copy of the scores.

This is a small amount of deliberate overlap: the Python export and SQL view express the same transformation, so tests can compare their behavior. The runtime checks apply to the Python perspectives; database constraints and SQL tests cover the stored model and queries.

The rest of the analysis can now group by a single team column instead of writing separate home and away cases in every report.


# Read the derived metrics
## 4. What the SQL is doing

Open projects/nfl/sql/schema.sql. The game_log view joins team perspectives back to game dates and season. It then uses LAG(gameday), partitioned by season and team, to find each team's previous loaded game date. Ordering by date and game_id makes the sequence explicit.

computed_rest_days is the difference between those dates. The first loaded game has no previous date, so its computed rest is null. Null means unavailable, not zero days of rest. In a postseason-only database, the first playoff game also lacks the preceding regular-season game needed for that calculation.

source_rest_days comes directly from the original schedule. rest_advantage_days uses the team's source rest minus its opponent's source rest. These are related fields, but they answer different questions. A mismatch between source rest and computed rest is a reason to inspect the schedule and definitions, not automatic proof that either is wrong.

### Rolling margin with a worked example

Suppose a team has margins +7, -3, +10 and -6 in four consecutive games. The trailing averages are 7, 2, 4.67 and 0.33. Early games use the observations available: the second average is (7 - 3) / 2. The fourth average uses only -3, +10 and -6.

The SQL window is ROWS BETWEEN 2 PRECEDING AND CURRENT ROW. That last phrase matters: the current game's result is already included. This is useful for describing recent performance, but would leak the outcome if used unchanged to predict that same game.

### Records, scoring and rest groups

team_summary.sql counts wins, losses and ties from margin, averages points for and against, and sums margin for point differential. The ordering in that report is not the NFL's full official standings tiebreaker system.

rest_cohorts.sql uses home-team perspectives only. Its home win rate is home wins divided by decisive games, excluding ties from that denominator. Five wins, four losses and one tie give 5 / 9, not 5 / 10. If every game is tied, the win rate is null because there are no decisive games.

Wilson intervals accompany the rest-group rates as a descriptive indication of sample uncertainty. They do not adjust for opponent quality or make the rest comparison causal.


# Find the outputs and understand failures
## 5. Checks before trusting a summary

Every load checks four properties of the Python transformation: exactly two perspectives per game; unique game/team keys; equal total points scored and conceded; and agreement with the source opponent, score, home flag and rest advantage. A failure raises an error before database publication.

Balanced scoring alone is not enough. Swapping both scores might preserve totals while assigning the wrong result to a team. That is why the source-agreement check is separate. The tests intentionally corrupt a rest advantage to verify that the check fails rather than merely reporting success for correct inputs.

### Where the generated files go

The default folder is projects/nfl/output. warehouse.sqlite is the database. team_summary.csv and game_breakdowns.csv are the main analysis exports. fact_games.csv and fact_team_games.csv show the transformation's inputs and team perspectives. rest_cohorts.csv contains the grouped rest analysis. quality_report.json records source hashing, accepted/excluded counts, season, scope and transformation-check results.

To inspect a selected game, copy its game_id from the team game log and use:

```text
python projects/nfl/explore.py games --game 2024_01_NYJ_SF
```

### How much recovery protection exists?

projects/warehouse.py loads a staging SQLite file. It replaces warehouse.sqlite only after the load, constraints and foreign-key check succeed. A failed load preserves the old database. An empty season/scope selection also fails without replacing it.

The CSVs and database are not published as one indivisible bundle. Some CSVs are written before the database and others afterward. An interrupted run can leave files from different attempts together. After a failure, fix the cause and rerun the full pipeline before treating the output folder as a consistent result set.

This is simpler than the F1 run-directory design. A useful improvement would be to apply that same completed-run pointer pattern here. The current project should not be described as having that feature already.
