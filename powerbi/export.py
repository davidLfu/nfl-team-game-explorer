"""Export both saved regular seasons to a related Power BI model.

Run from the repository root: python powerbi/export.py
The source CSVs remain separate; exported rows carry their season and game ID.
"""

from contextlib import closing
import argparse
import csv
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "projects/nfl"))
from pipeline import run


def export_data(destination=None):
    """Build 2023 and 2024 REG through the existing validated pipeline."""
    destination = Path(destination or ROOT / "powerbi/data")
    destination.mkdir(parents=True, exist_ok=True)
    games, team_games, sources = [], [], []
    for season, filename in [(2023, "games_2023.csv"), (2024, "games.csv")]:
        with tempfile.TemporaryDirectory() as temporary:
            quality = run(
                ROOT / "projects/nfl/data" / filename, temporary, season, "REG"
            )
            with closing(
                sqlite3.connect(Path(temporary) / "warehouse.sqlite")
            ) as connection:
                connection.row_factory = sqlite3.Row
                games.extend(
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM fact_games ORDER BY gameday, game_id"
                    )
                )
                team_games.extend(
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM game_log ORDER BY gameday, game_id, team"
                    )
                )
            sources.append(
                {
                    "season": season,
                    "source_sha256": quality["source_sha256"],
                    "scope": "REG",
                }
            )
    # game_id is the relationship key, so duplicates would make the model ambiguous.
    if len({game["game_id"] for game in games}) != len(games):
        raise ValueError("Game IDs must be unique across exported seasons")
    if len(team_games) != 2 * len(games):
        raise ValueError("Expected exactly two team perspectives per exported game")
    tables = {
        "Games": games,
        "TeamGames": team_games,
        "Teams": [
            {"team": team} for team in sorted({row["team"] for row in team_games})
        ],
    }
    for table, rows in tables.items():
        with (destination / f"{table}.csv").open(
            "w", newline="", encoding="utf-8"
        ) as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    manifest = {
        "tables": {name: len(rows) for name, rows in tables.items()},
        "sources": sources,
    }
    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, help="CSV output folder; default powerbi/data"
    )
    arguments = parser.parse_args()
    print(json.dumps(export_data(arguments.output), indent=2))
