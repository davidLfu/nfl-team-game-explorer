# NFL Team & Game Explorer

![Project cover](docs/cover.png)

Real 2023 and 2024 NFL results transformed into team summaries, game breakdowns, rolling margins and rest comparisons.

Standalone Python + SQL project by David Fu, developed with AI assistance as an educational portfolio. It runs independently of the other sports repositories.

## Run

Python 3.10+; pipelines need no external packages or API keys. Run from this repository folder.

```sh
python projects/run_all.py
python projects/nfl/pipeline.py --season 2023 --source projects/nfl/data/games_2023.csv --output projects/nfl/output/2023
python -m unittest discover -s tests -v
```

Bundled data supports offline execution. Generated databases and reports are excluded from Git.

## Interactive explorer

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
.\.venv\Scripts\python.exe -m streamlit run projects/app.py
```

On macOS/Linux use `.venv/bin/python`. Open the local URL printed by Streamlit. This app contains only this repository's project.

## Understand the project

- [Project documentation](projects/nfl/README.md)
- [PDF walkthrough](docs/walkthrough.pdf)
- [Source and SQL](projects/nfl/)

The PDF was written for the combined portfolio: substitute this checkout folder for its original Windows folder. F1/NFL project switching no longer applies; the standalone app opens its own sport directly. Commands using `projects/nfl/` remain valid. Some original documentation links refer to the combined portfolio, available at https://github.com/davidLfu/sports-data-portfolio.

Cover artwork is an illustration, not an application screenshot. These are descriptive educational tools, not production or live services. See project documentation for data provenance and metric limitations.
