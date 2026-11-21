# NFL Team & Game Explorer

The intermediate upgrade adds configurable seasons/scope, SQL team/game reports, date-based rest checks, and Streamlit exploration. Start with [UPGRADE.md](UPGRADE.md) and [the run guide](https://github.com/davidLfu/sports-data-portfolio/blob/main/START_HERE.md). The original project notes below remain relevant for the default 2024 regular-season analysis.

# NFL | Schedule-to-Team-Game Data Pipeline

**Question:** How do observed home win rates differ when the home team has more, equal, or less rest than the away team?

**Stack:** Python standard library + SQLite SQL. No external packages or database server required.

## Run from the portfolio root

```text
python projects/nfl/pipeline.py
```

Read this project's `output/findings.md`, `output/rest_cohorts.csv`, and `output/quality_report.json`.

## Dataset and provenance

Real [nflverse/nfldata](https://github.com/nflverse/nfldata) schedule/results data by Lee Sharpe. Downloaded November 13, 2026 from https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv and filtered to `season == 2024` before storing the snapshot. The saved file contains 285 games including playoffs; the analysis accepts 272 regular-season games and excludes 13 postseason games as outside scope. The source branch is mutable; the quality report hashes the local snapshot. Retain attribution and verify upstream dataset permissions before redistribution or commercial use; this project grants no rights to upstream data.

## Engineering design

`fact_games.csv`: one completed regular-season game per `game_id`. Missing scores are rejected, not filled with zero. `fact_team_games.csv`: two rows per game, key `(game_id, team)`, with opponent, venue flag, points for/against, result, and rest advantage.

The aggregate uses one observation per game to avoid counting both teams as independent outcomes. Home win rate is home wins divided by decisive games, excluding ties. Each cohort includes games, wins, ties, denominator, and a 95% Wilson interval. Tests check two team rows per game, unique keys, 17 appearances per team, and conservation of points.

## Limits and next contribution

This is an association, not a causal rest effect or predictive model. Team strength, travel, calendar, and repeated-team dependence are uncontrolled. Intervals use an independent-binomial approximation. Rest is taken from the source and not recomputed; first-week rest conventions need special attention. No pregame forecast or claim of predictive accuracy is made.

Next: join dates to recompute rest, flag first-game conventions, and compare with source fields. A future predictive model should use chronological training/test splits and only information known before kickoff.

**Interview demo:** Explain why 272 games become 544 team-game rows, why aggregation returns to one observation per game, and why a missing score differs from a real zero.

## SQL integration

The pipeline now builds `output/warehouse.sqlite` using `sql/schema.sql`. Analysis queries are stored in this project's `sql/` directory and run automatically. See the [SQL walkthrough](https://github.com/davidLfu/sports-data-portfolio/blob/main/projects/SQL_GUIDE.md) for tables, keys, metrics, and example commands.
