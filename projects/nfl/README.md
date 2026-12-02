# Reading the NFL code

[Project overview](../../README.md) · [Walkthrough](../../docs/walkthrough.md) · [PDF guide](../../docs/walkthrough.pdf)

Use [the main README](../../README.md) for installation and commands, or [the walkthrough](../../docs/walkthrough.md) / [PDF](../../docs/walkthrough.pdf) for a step-by-step explanation.

## Follow one game

Start in `pipeline.py` at `run`. Read the source, follow `clean` into `../common.py`, then return to the home/away loop. The loop creates two perspectives and passes them to `check_transformations`. Each check protects a different property; balanced scoring does not by itself prove that the right team received the score.

Next read `sql/schema.sql`. Only the original game is stored in `fact_games`. `team_games` is a view combining home and away rows with UNION ALL, and `game_log` adds dates and window calculations. `../warehouse.py` loads the staging database and replaces the published database after a successful commit.

| File | Purpose |
| --- | --- |
| `sql/team_summary.sql` | One season summary per team, including rest mismatch counts. |
| `sql/game_breakdown.sql` | A team's games or both perspectives of one selected game. |
| `sql/rest_cohorts.sql` | Home-game groups by relative rest, with explicit tie handling. |
| `explore.py` | Parameterized queries for the terminal and app. |
| `../app.py` | Finds built season/scope databases and displays the selected reports. |
| `../refresh_data.py` | Optional network refresh; the saved examples do not need it. |

The project exports Python team perspectives as CSV and derives SQL perspectives from stored games. That overlap is intentional and gives tests a way to check the transformation in more than one form.

The default `output/` folder holds 2024 REG. A separately built `output/2023/` holds 2023 REG. Do not mix files from those folders when reconciling a season total. For formulas, scope and recovery details, read [the design notes](UPGRADE.md).
