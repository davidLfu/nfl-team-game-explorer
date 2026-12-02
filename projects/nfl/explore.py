"""Team/game reports from the NFL warehouse, using bound query parameters."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent


def explore(database, name="teams", team=None, game=None):
    if name not in ("teams", "games"):
        raise ValueError("Choose teams or games")
    sql = (
        HERE / "sql" / ("team_summary.sql" if name == "teams" else "game_breakdown.sql")
    ).read_text(encoding="utf-8")
    with closing(
        sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)
    ) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, dict(team=team, game=game))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=("teams", "games"))
    parser.add_argument("--team")
    parser.add_argument("--game")
    parser.add_argument(
        "--database", type=Path, default=HERE / "output/warehouse.sqlite"
    )
    args = parser.parse_args()
    print(json.dumps(explore(args.database, args.name, args.team, args.game), indent=2))
