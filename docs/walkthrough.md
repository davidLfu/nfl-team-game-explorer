# NFL Team & Game Explorer
## 1. The question behind the project

A schedule file is organized around games, but most questions about a season are organized around teams. How did San Francisco perform over its last three games? Did its scoring margin change through the season? How much rest did it have compared with an opponent? Answering those questions directly from separate home and away columns creates repetitive logic.

This project turns each completed game into two team perspectives and uses those perspectives for summaries and game logs. The main work is the transformation: keeping scores, opponents, dates and rest consistent while changing what one row represents.

The saved nflverse data covers the 2023 and 2024 seasons. Each file has 285 games: 272 regular-season games and 13 postseason games. The default run selects the 2024 regular season, giving 272 game rows and 544 team-game perspectives. The 2023 example is built separately. Each database represents one season and one scope.

### What you can explore

The app shows a team's record, points per game, point differential and game log. Selecting an individual game shows both opponents' perspectives. SQL adds the team's previous loaded game date, computed rest days and a trailing three-game average margin. A separate report groups home games by whether the home team had more, less or equal rest.

For an orientation check, the saved 2024 San Francisco regular-season record is 6-11-0. The 2023 example is 12-5-0. Those are useful checks that you selected the intended season; they are not results produced by a forecasting model.

### Keep the claim narrow

These are score and schedule analyses. There is no play-by-play model, player analysis, injury adjustment or prediction system. A rest comparison describes the games in a group; it does not establish that extra rest caused the difference in outcomes. Opponent strength, travel and other factors are not controlled.

This is a student portfolio project developed with AI assistance. The documentation focuses on the actual transformations and the checks that make their outputs easier to trust.

---
# Run it and choose a team
## 2. Start from the repository folder

Open nfl-team-game-explorer in VS Code, then open a terminal in that folder. Do not start inside projects/nfl. The pipeline needs Python 3.10 or later and uses the standard library.

```text
python projects/nfl/pipeline.py
python projects/nfl/explore.py teams --team SF
python projects/nfl/explore.py games --team SF
```

The first command builds the 2024 regular-season database and reports from the included file. The other commands read that database. They do not download new games. The team query summarizes the season; the games query prints the individual observations behind it.

### Open the interactive app

```text
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-app.txt
.venv/Scripts/python.exe -m streamlit run projects/app.py
```

On macOS/Linux use .venv/bin/python instead. Open the local URL printed in the terminal and leave the process running. Select 2024 / REG and SF, inspect the 17-game log, then choose one game. Its two rows should tell the same story from opposite sides.

### Add the second saved season

Enter the following as one command. The line breaks here are only for readability:

```text
python projects/nfl/pipeline.py --season 2023
  --source projects/nfl/data/games_2023.csv
  --output projects/nfl/output/2023
```

Refresh the app and choose 2023 / REG. Keeping the outputs separate allows the app to discover both databases without overwriting 2024. Changing --season alone does not select a different input file; --source must point to the matching season.

Missing Streamlit means the app dependencies were not installed in the Python environment you launched. A missing season dropdown usually means its database has not been built. If a command cannot locate a file, check the terminal's working directory first.

---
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

---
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

---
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

---
# Extend it without changing the question
## 6. Read the code in a useful order

Start with pipeline.py for validation and the two-perspective loop. Read sql/schema.sql for the stored game and the SQL views. Then read sql/team_summary.sql, sql/game_breakdown.sql and explore.py for filtering and report queries. projects/app.py is the last step: it locates built databases and presents those reports.

To compare postseason results, enter this as one command:

```text
python projects/nfl/pipeline.py --scope POST
  --output projects/nfl/output/playoffs
```

The default source remains the saved 2024 file. POST selects its 13 playoff games; ALL includes both regular and postseason games. Use different output folders to keep analyses available side by side. Season and scope are analysis choices, not labels you can change after building the database.

### Bringing in another season

```text
python projects/refresh_data.py nfl --season 2025
  --destination projects/nfl/data/games_2025.csv
```

Enter this as one line. It downloads data and saves retrieval metadata. Then build with --season 2025, the matching --source path and a separate --output folder. This is an optional network operation; the bundled examples do not require it. Inspect rejected records because a downloaded season can contain incomplete games.

### What to test and explain

Run python -m unittest discover -s tests -v. There are nine pipeline tests and one optional app test at this revision. The app test needs Streamlit plus both saved seasons built. It switches seasons and checks the San Francisco records and game breakdown; GitHub Actions prepares these prerequisites.

To explain the project, use one game to reconstruct both perspectives, then calculate a team's first three rolling margins by hand. Explain why the first computed rest value is unknown and why a current-game rolling metric is unsuitable as a pregame predictor.

Future work could add play-by-play using documented game keys, or reconcile franchise identifiers across seasons. Neither is implemented now. Source abbreviations are kept, and the home label is not adjusted for neutral-site games. Source: nflverse/nfldata, https://github.com/nflverse/nfldata. This project is independent of the NFL and its teams.
