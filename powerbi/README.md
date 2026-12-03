# NFL in Power BI

Two pages explore the saved 2023 and 2024 regular seasons: **Season overview** and **Game log & rolling margin**.

## Open the report

1. Download or clone the **whole repository**, keeping the folders together.
2. Install [Power BI Desktop for Windows](https://www.microsoft.com/en-us/power-platform/products/power-bi/desktop).
3. Open `powerbi/NFLExplorer.pbip` in Desktop. If your version requires it, enable Power BI Project support under File > Options and settings > Options > Preview features, then restart.
4. Click **Refresh**. The model includes the saved example as embedded CSV data, so the first refresh does not need a local path or API key.
5. Follow the page suggestions below. Save your work in Desktop; you can also save a `.pbix` copy there.

These are editable PBIP project files, not screenshots or a prebuilt PBIX. The definitions were checked against Microsoft's JSON schemas and the exported data is covered by Python tests. **Power BI Desktop was unavailable during development, so opening, executing the DAX/Power Query, and checking the rendered visuals still need verification in Desktop.**

## Refresh from the Python exports

From the repository root:

```sh
python powerbi/export.py
```

This rebuilds the saved source data using the existing Python/SQL pipeline and writes CSV tables to `powerbi/data`. It does not fetch live data. Wait for the command to finish before refreshing Power BI.

In Desktop, use **Transform data > Manage parameters**, set `DataFolder` to the full path of your `powerbi/data` folder, then choose **Close & Apply**. For example, `C:\Projects\nfl-team-game-explorer\powerbi\data`. Subsequent refreshes will read those CSVs.

Leaving `DataFolder` empty uses the original embedded example, even after you rerun Python. The embedded example is deliberately fixed; use the folder parameter to see updated exports. This is a local import report, not a live connection or an automatically scheduled Power BI Service refresh.

## How the pieces fit

`export.py` calls the existing pipeline rather than reimplementing its cleaning rules. CSV files are the bridge between SQLite and Power BI, so no SQLite ODBC driver is required. `manifest.json` records source information and exported counts.

The `.SemanticModel/model.bim` file contains the tables, relationships, Power Query loading steps and DAX measures. The `.Report` directory contains the page layouts. `measures.dax` is a readable reference copy of the measures already installed in the model; you do not need to paste them manually. If you change a measure in Desktop, update that reference copy too.

Python and SQL still do the data preparation. Power Query (M) reads the exported tables, and DAX calculates results under the report's current filters. The larger JSON files are Power BI's storage format, not extra Python code to learn.

## Start with these questions

On **Season overview**, choose 2024 and SF. You should see **17 games**, **6 wins**, **11 losses** in the table, and a decisive-game win rate of **35.3%**. Clear Team to compare all teams within the selected season.

On **Game log & rolling margin**, choose one season and team. The line shows the scoring margin averaged across the current game and up to two previous games. Select a game ID to inspect its row. Clear the Team filter while retaining that game ID to see both opponents' perspectives.

Slicers are page-specific: selecting SF on the overview does not automatically select it on the game-log page. Clear the game ID filter to restore the full season's line.

## Model and calculations

| Table | One row represents | Relationship |
| --- | --- | --- |
| Games | One completed game | Filters TeamGames by game_id |
| Teams | One team abbreviation | Filters TeamGames by team |
| TeamGames | One team's perspective on a game | Central fact table |

Across both regular seasons, the exports contain **544 games**, **1,088 team perspectives** and **32 teams**. A game appears once in Games and twice in TeamGames. All relationships filter toward TeamGames.

The Games measure counts distinct game IDs in the filtered team perspectives. Counting TeamGames rows would double the league's game count. Points per appearance averages one team's score per game; it is not the combined score of both opponents.

Win rate divides wins by wins plus losses, excluding ties. Point differential sums points scored minus points conceded. At league level that sum is zero because every positive margin has an opposite negative margin; choose a team for a meaningful season total.

Rolling margin comes from the existing SQL calculation and includes the current game. It describes recent results and is not a pregame prediction. The line requires one team and season. Rest values come from consecutive game dates; missing prior games produce blank rest values, not zero-day rest.

## Using another season

The current exporter deliberately builds the two included source files. To add a season, collect a source file with the same columns using the [NFL instructions](../projects/nfl/README.md), then add its `(season, filename)` pair to the short list in `export.py`. Rerun the exporter, check its counts, and refresh using `DataFolder`. This report does not ingest live play-by-play or player tracking data.
