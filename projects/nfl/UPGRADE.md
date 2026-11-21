# NFL — intermediate upgrade

The schedule project now answers team and individual-game questions with real 2023 and 2024 data. It deliberately stops short of the F1 snapshot/run architecture and richer multi-source joins.

## Commands

```text
python projects/nfl/pipeline.py --season 2024 --scope REG
python projects/nfl/pipeline.py --season 2024 --scope POST --output projects/nfl/output/playoffs
python projects/nfl/explore.py teams --team SF
python projects/nfl/explore.py games --team SF
python projects/nfl/explore.py games --game 2024_01_NYJ_SF
```

The last command is an example game identifier; use IDs from the team game log for the saved dataset. `--scope ALL` includes regular and postseason games. Each warehouse contains one selected season and scope, not merged seasons. The optional app lists locally built databases that have season/scope quality metadata.

## New SQL behavior

`game_log` joins team perspectives to game dates and uses `LAG` to find the previous loaded game date for each team/season. Its first observed game has null computed rest, not zero. Compare computed days with source rest; mismatches are descriptive audit signals. In POST scope, rest before the first postseason game cannot be reconstructed from the postseason-only input.

`team_summary.sql` produces wins/losses/ties, scoring averages, differential and rest mismatch counts. `game_breakdown.sql` returns a selected team's games or both perspectives of an individual game. Filters use bound parameters. Trailing-three-game margins include the current game; they are descriptive and must not be reused as pregame predictors without shifting them.

Missing scores are rejected, not treated as 0. Out-of-scope games are excluded intentionally. An empty selected season/scope fails before replacing the previous warehouse. The existing staging database protects publication of a failed database load, but all CSVs and database files are not an atomic bundle as in the new F1 tool.

## Source and remaining work

Data: [nflverse/nfldata](https://github.com/nflverse/nfldata), maintained by Lee Sharpe. The 2023 refresh includes retrieval metadata and a file hash. Existing 2024 snapshot attribution is in README; the pipeline report hashes both inputs. Downloaded schedule data can include future/incomplete games; these are excluded from completed-game analyses.

No play-by-play, offensive efficiency model, injury/roster features, forecasts, or causal rest estimate exists. No neutral-site control is included in the home/away label. Source abbreviations are retained; franchise renames are not reconciled across years. A future extension can add box scores or play-by-play with documented keys and denominator policies.

## Primary focus: transformations

Every load now runs four explicit transformation checks before database publication: two perspectives per game, unique team/game keys, balanced scoring totals, and each perspective's agreement with its source score/opponent/venue/rest fields. Results appear in `quality_report.json` as `transformation_checks`. Both included regular seasons together contain 544 games, producing 1,088 team-game perspectives in separate databases.
