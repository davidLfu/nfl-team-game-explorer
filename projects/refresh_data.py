"""Explicit, optional public-data refresh. Default project runs use saved data."""

import argparse
import csv
import io
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
SOURCES = dict(
    f1="https://api.openf1.org/v1/laps?session_key=9158",
    nfl="https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv",
)


def refresh(name, season=2024, destination=None):
    request = Request(SOURCES[name], headers={"User-Agent": "DavidFu-Portfolio/1.0"})
    with urlopen(request, timeout=45) as response:
        text = response.read().decode("utf-8")
    destination = (
        Path(destination)
        if destination
        else HERE / name / "data" / ("laps.json" if name == "f1" else "games.csv")
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(".tmp")
    if name == "f1":
        rows = json.loads(text)
        if not isinstance(rows, list) or not rows:
            raise ValueError("Expected nonempty lap records")
        temp.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    else:
        rows = [
            r
            for r in csv.DictReader(io.StringIO(text))
            if r.get("season") == str(season)
        ]
        if not rows:
            raise ValueError(f"No {season} season rows found")
        with temp.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    temp.replace(destination)
    destination.with_suffix(destination.suffix + ".provenance.json").write_text(
        json.dumps(
            dict(
                source_url=SOURCES[name],
                fetched_at_utc=datetime.now(timezone.utc).isoformat(),
                season=season if name == "nfl" else None,
                rows=len(rows),
                sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
            ),
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Refreshed {name}: {len(rows)} rows from {SOURCES[name]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=SOURCES)
    parser.add_argument("--season", type=int, default=2024)
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    refresh(args.project, args.season, args.destination)
