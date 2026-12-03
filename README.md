# NEXUS — API Reliability & Performance Observatory

Day 19 of the 60-Day Project Marathon. A dark-mode Streamlit dashboard for API request analytics and SLO monitoring.

## Features
- Reproducible synthetic API telemetry with adjustable incident intensity and request volume
- Custom CSV uploads with timestamp, endpoint, status_code and latency_ms
- Traffic and error-rate timelines; p50/p95/p99 latency and endpoint rankings
- SLO checks for successful-request rate and P95 latency
- Candidate incident windows based on configurable error-rate thresholds
- CSV logs, endpoint summaries and JSON SLO report downloads

## Quick start (Windows PowerShell)
```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

If your browser does not open automatically, visit http://localhost:8501.

## CSV format
Required columns: `timestamp`, `endpoint`, `status_code`, `latency_ms`.
Optional columns: `method`, `region`.

```csv
timestamp,endpoint,status_code,latency_ms,method,region
2026-11-18 09:15:00,/api/search,200,245.2,GET,ap-south
2026-11-18 09:16:00,/api/search,503,935.1,GET,ap-south
```

## Notes
This is an educational observability prototype. The demo uses synthetic request records and simulated incidents. The SLO evaluation is based on the filtered records, not a production telemetry feed. HTTP status >=400 counts as an unsuccessful request. P95 is the observed 95th percentile. An alert candidate is not a confirmed incident.
