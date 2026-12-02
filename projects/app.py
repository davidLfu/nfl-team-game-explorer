"""Private local explorer for F1 and NFL. Run with streamlit run projects/app.py."""

import json
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "nfl"))
from explore import explore

st.set_page_config(page_title="David Fu | NFL Team & Game Explorer", layout="wide")
st.title("NFL Team & Game Explorer")
st.caption("David Fu · Python + SQL · historical, reproducible analysis")


def table(rows, filename):
    if not rows:
        st.info("No records match these filters. Try a different selection.")
        return
    frame = pd.DataFrame(rows)
    st.dataframe(frame, hide_index=True)
    st.download_button(
        "Download this result as CSV",
        frame.to_csv(index=False),
        filename,
        "text/csv",
        key=filename,
    )


candidates = [HERE / "nfl/output/warehouse.sqlite"] + sorted(
    (HERE / "nfl/output").glob("*/warehouse.sqlite")
)
available = {}
for candidate in candidates:
    quality_path = candidate.parent / "quality_report.json"
    if candidate.exists() and quality_path.exists():
        metadata = json.loads(quality_path.read_text())
        available[
            f"{metadata.get('season','unknown')} · {metadata.get('scope','REG')}"
        ] = candidate
if not available:
    st.info("Build the NFL dataset first: python projects/nfl/pipeline.py")
    st.stop()
selection = st.sidebar.selectbox("Season / scope", list(available))
database = available[selection]
summaries = explore(database)
team = st.sidebar.selectbox("Team", [r["team"] for r in summaries], key="nfl_team")
summary = next(r for r in summaries if r["team"] == team)
st.subheader(f"{team} · {selection}")
a, b, c = st.columns(3)
a.metric("Record", f"{summary['wins']}-{summary['losses']}-{summary['ties']}")
b.metric("Points per game", summary["points_per_game"])
c.metric("Point differential", summary["point_differential"])
games = explore(database, "games", team)
st.subheader("Game log")
st.caption(
    "Trailing-three-game margin includes the selected game; it is descriptive, not a pregame feature."
)
table(games, "nfl_team_games.csv")
game = st.selectbox("Game breakdown", [r["game_id"] for r in games])
table(explore(database, "games", game=game), "nfl_game_breakdown.csv")
st.caption(
    "Source: nflverse/nfldata, Lee Sharpe. Score/rest analysis only; no play-by-play or causal/predictive claims."
)
