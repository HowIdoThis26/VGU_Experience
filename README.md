# Malware URL Threat-Feed Explorer

Offline, defensive-only analysis of URLhaus (abuse.ch) snapshots. **Never visit the listed URLs, retrieve payloads, or execute samples.**

## Setup

Python 3.11+.

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Run

From the project folder:

```
python src\main.py
```

| Option | Action |
|---|---|
| 1 | Summarize snapshot 1 |
| 2 | Filter by tag, status, hostname (including subdomains) and date range |
| 3 | Data quality: duplicate URLs, malformed URLs, invalid or missing timestamps |
| 4 | Write reports and plots |
| 5 | Compare snapshot 1 with snapshot 2 |
| 6 | Exit |

## Data

The program reads two frozen snapshots:

- `src/Dataset.json` (snapshot 1, 114,734 records, dateadded 2026-10-16 to 2026-11-15)
- `src/Dataset_2026-11-25.json` (snapshot 2, 60,638 records, dateadded 2026-10-26 to 2026-11-25)

Source, download method, download time and SHA-256 are documented in `DATA_SOURCE.md`.

## Outputs

All outputs are written under `src/output/`.

- `report/summary.txt`, `report/summary.csv` (option 4)
- `report/validation_30.csv` (option 4, created only if it does not exist)
- `plots/`: five PNG charts (option 4)
  - URLs added over time
  - top 10 tags
  - online vs offline, GitHub hosts and other hosts
  - top 10 hostnames
  - URLs added per day, both snapshots
- `comparison/comparison.txt`, `comparison/comparison.csv` (option 5)

## Validation

`validation_30.csv` lists 30 randomly sampled records (seed 13). It is a checklist, not evidence that checks were done. Compare each row with the snapshot file offline, mark Y/N for URL, status, tags and date, and record the reviewer and review date.

## Scope

All processing is local; only metadata strings are parsed. Frequency in the feed is not the same as risk severity. Two snapshots are not enough to establish a long-term trend.
