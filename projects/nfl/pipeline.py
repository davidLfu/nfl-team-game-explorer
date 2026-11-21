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
    counts = Counter(r["game_id"] for r in team_games)
    checks = dict(
        two_perspectives_per_game=len(team_games)==2*len(games) and set(counts)=={r["game_id"] for r in games} and all(n==2 for n in counts.values()),
        unique_team_game_keys=len({(r["game_id"],r["team"]) for r in team_games})==len(team_games),
        scoring_totals_reconcile=sum(r["points_for"] for r in team_games)==sum(r["points_against"] for r in team_games),
    )
    by_key={(r["game_id"],r["team"]):r for r in team_games}
    checks["perspectives_match_source"] = all(
        (g["game_id"],g[f"{side}_team"]) in by_key and
        all(by_key[(g["game_id"],g[f"{side}_team"])][field]==value for field,value in {
            "opponent":g[f"{other}_team"], "points_for":int(g[f"{side}_score"]),
            "points_against":int(g[f"{other}_score"]), "is_home":int(side=="home"),
            "rest_advantage_days":int(g[f"{side}_rest"])-int(g[f"{other}_rest"])
        }.items()) for g in games for side,other in (("home","away"),("away","home")))
    if not all(checks.values()):
        raise ValueError(f"Transformation consistency checks failed: {checks}")
    return checks


def validate(row, season=2024, scope="REG"):
    for field in ("game_id", "home_team", "away_team"):
        if not row.get(field):
            return f"missing {field}"
    if row["home_team"] == row["away_team"]:
        return "team cannot play itself"
    if row.get("game_type") not in (("REG", "WC", "DIV", "CON", "SB") if scope == "ALL" else ("WC", "DIV", "CON", "SB") if scope == "POST" else ("REG",)):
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
    if type(season) is not int or not 1999 <= season <= 2100 or scope not in ("REG", "POST", "ALL"):
        raise ValueError("Invalid season or scope")
    source = Path(source) if source else HERE / "data/games.csv"
    output = Path(output) if output else HERE / "output"
    output.mkdir(parents=True, exist_ok=True)
    rows = read_csv(source)
    accepted, rejected, duplicates = clean(rows, ("game_id",), lambda r: validate(r,season,scope))
    if not accepted:
        raise ValueError("No completed games match the selected season/scope; previous warehouse preserved")
    game_columns = ["game_id", "season", "gameday", "home_team", "away_team", "home_score", "away_score", "home_rest", "away_rest"]
    write_csv(output / "fact_games.csv", [{k: r[k] for k in game_columns} for r in accepted], game_columns)
    team_games = []
    for row in accepted:
        for side, other in (("home", "away"), ("away", "home")):
            margin = int(row[f"{side}_score"]) - int(row[f"{other}_score"])
            advantage = int(row[f"{side}_rest"]) - int(row[f"{other}_rest"])
            team_games.append(dict(game_id=row["game_id"], team=row[f"{side}_team"], opponent=row[f"{other}_team"],
                                   is_home=int(side == "home"), points_for=int(row[f"{side}_score"]),
                                   points_against=int(row[f"{other}_score"]), rest_advantage_days=advantage,
                                   result="W" if margin > 0 else "L" if margin < 0 else "T"))
    transformation_checks = check_transformations(accepted,team_games)
    write_csv(output / "fact_team_games.csv", team_games,
              ["game_id", "team", "opponent", "is_home", "points_for", "points_against", "rest_advantage_days", "result"])
    database = build(HERE, output, [
        ("dim_teams", ["team"], [dict(team=t) for t in sorted({r[k] for r in accepted for k in ("home_team", "away_team")})]),
        ("fact_games", game_columns, accepted),
    ])
    query(database, HERE / "sql/team_standings.sql", output / "team_standings.csv")
    for name in ("teams","games"):
        results=explore(database,name)
        write_csv(output / ("team_summary.csv" if name=="teams" else "game_breakdowns.csv"),results,list(results[0]))
    metrics = query(database, HERE / "sql/rest_cohorts.sql")
    for metric in metrics:
        metric["wilson_low"], metric["wilson_high"] = wilson(metric["home_wins"], metric["decisive_games"])
    write_csv(output / "rest_cohorts.csv", metrics, ["home_rest_cohort", "games", "home_wins", "ties", "decisive_games", "home_win_rate", "wilson_low", "wilson_high"])
    report = audit(output, source, rows, accepted, rejected, duplicates)
    report.update(season=season,scope=scope,transformation_checks=transformation_checks)
    (output / "quality_report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    lines = ["# NFL rest and home outcomes", "", f"Season: {season}; scope: {scope}. Completed games: {len(accepted)}. Team-game rows: {len(team_games)}.",
             "", "| Home rest vs away | Games | Home win rate (ties excluded) | 95% Wilson interval |", "| --- | --- | --- | --- |"]
    for r in metrics:
        lines.append(f'| {r["home_rest_cohort"]} | {r["games"]} | {r["home_win_rate"]} | {r["wilson_low"]}–{r["wilson_high"]} |')
    lines += ["", "Observational association, not a causal rest effect. Schedule, team strength, travel, and repeated teams are uncontrolled. Wilson intervals use an independent-binomial approximation; repeated-team dependence can affect uncertainty. Source rest fields are retained, not recomputed."]
    (output / "findings.md").write_text("\n".join(lines), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--season",type=int,default=2024)
    parser.add_argument("--scope",choices=("REG","POST","ALL"),default="REG")
    args = parser.parse_args()
    print(json.dumps(run(args.source,args.output,args.season,args.scope), indent=2))
