# Zippto Night Owl analysis

- `01_clean.sql` cleaning (DuckDB SQL)
- `q.py` the 12 queries; `answers.md` answers with their SQL
- `experiment.py`, `scenarios.py` free-delivery test and city scenarios
- `app.py` Streamlit dashboard, reads `orders_clean.parquet`

To rerun the analysis, add the dataset CSVs to this folder, then:
`pip install duckdb pandas scipy` and `python build.py`.
AI (Claude) was used to write the code; see the report.
