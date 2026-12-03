<p align="center">
  <img src="docs/cover.png" alt="NFL Team & Game Explorer - illustrated project cover" width="880">
</p>

# NFL Team & Game Explorer

From game results to team-level analysis with Python, SQLite, Streamlit and Power BI.

[![Project checks](https://github.com/davidLfu/nfl-team-game-explorer/actions/workflows/checks.yml/badge.svg)](https://github.com/davidLfu/nfl-team-game-explorer/actions/workflows/checks.yml)

[Quick start](#run-it) · [Power BI](powerbi/README.md) · [Walkthrough](docs/walkthrough.md) · [PDF guide](docs/walkthrough.pdf) · [Code map](projects/nfl/README.md)

---

A schedule file gives each game a home team and an away team. That works for recording a score, but it makes team-level questions awkward: a team's season is split across two sets of columns.

This project turns each completed game into two consistent team perspectives. From there, Python and SQL build team summaries, individual-game breakdowns, rolling scoring margins and rest comparisons. The focus is on getting that transformation right and being able to trace a summary back to the games behind it.

### At a glance

| Source | Included example | Analysis focus |
| --- | --- | --- |
| nflverse results | 2023 and 2024 seasons | Team-game transformations and SQL windows |

**Per regular season:** 272 games / 544 team perspectives / 32 teams.

## Power BI report

An editable two-page Power BI project is included alongside the Streamlit app. It has related data tables, slicers and DAX measures, with a Python exporter that reuses this project's SQL pipeline. See the [Power BI setup and model guide](powerbi/README.md) for opening and refreshing it. Desktop rendering and refresh still need verification in Power BI Desktop; the definitions and exported data have been checked separately.

## Run it

Open this repository folder in a terminal with Python 3.10+ available. These commands use the included 2024 results and need no external packages:

```sh
python projects/nfl/pipeline.py
python projects/nfl/explore.py teams --team SF
python projects/nfl/explore.py games --team SF
```

The first command selects the regular season and builds the database and reports. The next two show San Francisco's season summary and game log. The saved example should show a 6-11-0 record across 17 games.

To use the app on Windows:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-app.txt
.venv/Scripts/python.exe -m streamlit run projects/app.py
```

On macOS/Linux, replace the virtual-environment executable with `.venv/bin/python`. Open the URL printed in the terminal, choose a team, then select a game to see both opponents' perspectives.

The repository also includes 2023. Build it separately with this single command:

```sh
python projects/nfl/pipeline.py --season 2023 --source projects/nfl/data/games_2023.csv --output projects/nfl/output/2023
```

Refresh the app to switch between seasons. Each database contains one season and scope; the second build does not merge or replace the first.

## How one game becomes two perspectives

For an illustrative 24-17 home win, the home perspective has 24 points for, 17 against and a +7 margin. The away perspective has 17 for, 24 against and a -7 margin. Both share a game ID, so the team-game key is the combination of game ID and team.

Python exports those perspectives and checks them against the source. SQLite stores the game once and exposes both sides through the `team_games` view. The `game_log` view adds dates, previous-game rest and rolling margins. That lets later reports group by one team column instead of repeating home/away logic.

Each saved season has 285 source games. The default regular-season selection keeps 272 and intentionally excludes 13 playoff games, producing 544 team perspectives. Those excluded games are outside the requested scope, not necessarily bad data.

## Checks and interpretation

Every load verifies two perspectives per game, unique game/team keys, balanced scoring totals and agreement with the source opponent, scores, home flag and rest advantage. A staging database protects the previous database if a load fails. The CSVs and database are not published as one atomic bundle, so a failed run should be rerun before using all its reports together.

The trailing three-game margin includes the current game. It describes recent performance; it cannot be used unchanged as a feature for predicting that same game. The first loaded game has unknown computed rest, not zero rest. Rest-group win rates use home perspectives only and exclude ties from the decisive-game denominator.

There is no play-by-play, roster or injury model, prediction system, or causal estimate of the effect of rest.

## Understand the implementation

- [Full walkthrough](docs/walkthrough.md) / [PDF version](docs/walkthrough.pdf)
- [Code reading map](projects/nfl/README.md)
- [SQL calculations and design details](projects/nfl/UPGRADE.md)

Run `python -m unittest discover -s tests -v`. Nine tests cover pipeline and SQL behavior; one optional app test switches between the two seasons. For the app test, install Streamlit and build both saved seasons first. GitHub Actions does that setup automatically.

Data: [nflverse/nfldata](https://github.com/nflverse/nfldata). This is an independent student portfolio project developed with AI assistance. Cover artwork is illustrative, not a screenshot of the application.

---

**More projects:** [F1 Team & Session Explorer](https://github.com/davidLfu/f1-team-session-explorer) · [VALORANT Round-Event Analytics](https://github.com/davidLfu/valorant-round-event-analytics)
