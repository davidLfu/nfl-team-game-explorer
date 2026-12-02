"""nflverse season snapshot -> game facts, team-game facts, and rest cohorts."""

import json
import argparse
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import audit, clean, read_csv, wilson, write_csv
from warehouse import build, query
from explore import explore
from collections import Counter

HERE = Path(__file__).resolve().parent


def check_transformations(games, team_games):
    """Raise before publication if the two-perspective transformation loses fidelity."""
    perspective_counts = Counter(record["game_id"] for record in team_games)
    checks = dict(
        two_perspectives_per_game=len(team_games) == 2 * len(games)
        and set(perspective_counts) == {record["game_id"] for record in games}
        and all(n == 2 for n in perspective_counts.values()),
        unique_team_game_keys=len(
            {(record["game_id"], record["team"]) for record in team_games}
        )
        == len(team_games),
        scoring_totals_reconcile=sum(record["points_for"] for record in team_games)
        == sum(record["points_against"] for record in team_games),
    )
    perspectives_by_key = {
        (record["game_id"], record["team"]): record for record in team_games
    }
    # Balanced totals alone cannot catch scores assigned to the wrong team.
    # Compare every perspective with the original game's home/away fields.
    perspectives_match_source = True
    for game in games:
        for side, opponent_side in (("home", "away"), ("away", "home")):
            key = (game["game_id"], game[f"{side}_team"])
            perspective = perspectives_by_key.get(key)
            if perspective is None:
                perspectives_match_source = False
                break
            expected = {
                "opponent": game[f"{opponent_side}_team"],
                "points_for": int(game[f"{side}_score"]),
                "points_against": int(game[f"{opponent_side}_score"]),
                "is_home": int(side == "home"),
                "rest_advantage_days": int(game[f"{side}_rest"])
                - int(game[f"{opponent_side}_rest"]),
            }
            if any(perspective[field] != value for field, value in expected.items()):
                perspectives_match_source = False
                break
        if not perspectives_match_source:
            break
    checks["perspectives_match_source"] = perspectives_match_source
    if not all(checks.values()):
        raise ValueError(f"Transformation consistency checks failed: {checks}")
    return checks


def validate(row, season=2024, scope="REG"):
    """Return an exclusion reason, or None for a completed game in scope."""
    for field in ("game_id", "home_team", "away_team"):
        if not row.get(field):
            return f"missing {field}"
    if row["home_team"] == row["away_team"]:
        return "team cannot play itself"
    postseason_types = ("WC", "DIV", "CON", "SB")
    if scope == "ALL":
        allowed_game_types = ("REG",) + postseason_types
    elif scope == "POST":
        allowed_game_types = postseason_types
    else:
        allowed_game_types = ("REG",)
    if row.get("game_type") not in allowed_game_types:
        return "outside selected game scope"
    try:
        if int(row["season"]) != season:
            return "outside selected season"
        date.fromisoformat(row["gameday"])
        for field in ("home_score", "away_score", "home_rest", "away_rest"):
            if int(row[field]) < 0:
                return f"negative {field}"
    except (ValueError, KeyError, TypeError):
        return "missing or invalid date, season, score, or rest"
    return None


def run(source=None, output=None, season=2024, scope="REG"):
    """Validate a season, export team perspectives, build SQLite and report results."""
    if (
        type(season) is not int
        or not 1999 <= season <= 2100
        or scope not in ("REG", "POST", "ALL")
    ):
        raise ValueError("Invalid season or scope")
    source = Path(source) if source else HERE / "data/games.csv"
    output = Path(output) if output else HERE / "output"
    output.mkdir(parents=True, exist_ok=True)
    rows = read_csv(source)
    accepted, rejected, duplicates = clean(
        rows, ("game_id",), lambda record: validate(record, season, scope)
    )
    if not accepted:
        raise ValueError(
            "No completed games match the selected season/scope; previous warehouse preserved"
        )
    game_columns = [
        "game_id",
        "season",
        "gameday",
        "home_team",
        "away_team",
        "home_score",
        "away_score",
        "home_rest",
        "away_rest",
    ]
    write_csv(
        output / "fact_games.csv",
        [{k: record[k] for k in game_columns} for record in accepted],
        game_columns,
    )
    # Each source game becomes one home row and one away row.
    team_games = []
    for row in accepted:
        for side, opponent_side in (("home", "away"), ("away", "home")):
            margin = int(row[f"{side}_score"]) - int(row[f"{opponent_side}_score"])
            advantage = int(row[f"{side}_rest"]) - int(row[f"{opponent_side}_rest"])
            if margin > 0:
                result = "W"
            elif margin < 0:
                result = "L"
            else:
                result = "T"
            team_games.append(
                dict(
                    game_id=row["game_id"],
                    team=row[f"{side}_team"],
                    opponent=row[f"{opponent_side}_team"],
                    is_home=int(side == "home"),
                    points_for=int(row[f"{side}_score"]),
                    points_against=int(row[f"{opponent_side}_score"]),
                    rest_advantage_days=advantage,
                    result=result,
                )
            )
    transformation_checks = check_transformations(accepted, team_games)
    write_csv(
        output / "fact_team_games.csv",
        team_games,
        [
            "game_id",
            "team",
            "opponent",
            "is_home",
            "points_for",
            "points_against",
            "rest_advantage_days",
            "result",
        ],
    )
    # Store the game once; SQL views derive its two team perspectives.
    database = build(
        HERE,
        output,
        [
            (
                "dim_teams",
                ["team"],
                [
                    dict(team=t)
                    for t in sorted(
                        {
                            record[k]
                            for record in accepted
                            for k in ("home_team", "away_team")
                        }
                    )
                ],
            ),
            ("fact_games", game_columns, accepted),
        ],
    )
    query(database, HERE / "sql/team_standings.sql", output / "team_standings.csv")
    for name in ("teams", "games"):
        results = explore(database, name)
        write_csv(
            output / ("team_summary.csv" if name == "teams" else "game_breakdowns.csv"),
            results,
            list(results[0]),
        )
    metrics = query(database, HERE / "sql/rest_cohorts.sql")
    for metric in metrics:
        metric["wilson_low"], metric["wilson_high"] = wilson(
            metric["home_wins"], metric["decisive_games"]
        )
    write_csv(
        output / "rest_cohorts.csv",
        metrics,
        [
            "home_rest_cohort",
            "games",
            "home_wins",
            "ties",
            "decisive_games",
            "home_win_rate",
            "wilson_low",
            "wilson_high",
        ],
    )
    report = audit(output, source, rows, accepted, rejected, duplicates)
    report.update(
        season=season, scope=scope, transformation_checks=transformation_checks
    )
    (output / "quality_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    lines = [
        "# NFL rest and home outcomes",
        "",
        f"Season: {season}; scope: {scope}. Completed games: {len(accepted)}. Team-game rows: {len(team_games)}.",
        "",
        "| Home rest vs away | Games | Home win rate (ties excluded) | 95% Wilson interval |",
        "| --- | --- | --- | --- |",
    ]
    for record in metrics:
        lines.append(
            f'| {record["home_rest_cohort"]} | {record["games"]} | {record["home_win_rate"]} | {record["wilson_low"]}–{record["wilson_high"]} |'
        )
    lines += [
        "",
        "Observational association, not a causal rest effect. Schedule, team strength, travel, and repeated teams are uncontrolled. Wilson intervals use an independent-binomial approximation; repeated-team dependence can affect uncertainty. Source rest fields are retained, not recomputed.",
    ]
    (output / "findings.md").write_text("\n".join(lines), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--season", type=int, default=2024)
    parser.add_argument("--scope", choices=("REG", "POST", "ALL"), default="REG")
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.output, args.season, args.scope), indent=2))
