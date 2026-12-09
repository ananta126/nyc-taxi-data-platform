# NYC Taxi Data Engineering Platform

## Project Overview

An end-to-end batch data engineering platform built using NYC Yellow Taxi trip data.

The platform will ingest public data, preserve raw records, clean and validate data,
quarantine invalid records, create analytical data models, and support reporting.

## Architecture

- Source: NYC TLC Yellow Taxi Trip Data
- Ingestion: Python
- Storage: Parquet
- Processing: Python, DuckDB
- Transformation: SQL
- Orchestration: Apache Airflow
- Testing: Pytest
- BI: Power BI

## Data Architecture

- Bronze: Raw ingested data
- Silver: Cleaned and standardized data
- Gold: Business-ready analytical datasets
- Quarantine: Invalid or rejected records

## Business Metrics

- Daily trip volume
- Revenue proxy
- Average fare
- Average trip distance
- Pickup location popularity
- Payment type distribution

## Project Goals

- Build an end-to-end data pipeline
- Implement data quality checks
- Implement incremental processing
- Implement pipeline monitoring
- Build analytical data models
- Develop reporting dashboards

## Status

Phase 1 - Environment and repository setup

## DataSentry (milestone 1)

Local-first profiling for CSV and Parquet files using DuckDB (no full-dataset Pandas load).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m datasentry.desktop_app
```

Layout:

- `datasentry/` — profiler, schema discovery, column stats, reports, Tkinter UI
- `config/profiling_rules.yaml` — quality and anomaly rule placeholders
- `reports/` — generated Excel, CSV, and JSON outputs (gitignored)

Point the desktop app at TLC Yellow Taxi Parquet under `data/raw/` after download.
