# AERONEXIS
**AI-Driven Urban Air Pollution Intelligence & Intervention Platform**

A local full-stack environmental intelligence application featuring:
- Flask REST API and SQLite persistence
- Synthetic sensor telemetry clearly labelled as DEMO data
- Random Forest PM2.5 forecasting model trained on generated demonstration data
- Isolation Forest anomaly detection
- Explainable, heuristic pollution-source attribution (not regulatory source apportionment)
- Hotspot prioritization and intervention workflow
- Before/after intervention tracking
- Dark, responsive command-center interface

## Requirements
- Python 3.10+
- Internet connection for the Chart.js and Leaflet CDN assets (the application itself runs locally)

## Run on Windows
1. Extract the ZIP.
2. Open the `AERONEXIS` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks activation, run:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .venv\Scripts\Activate.ps1
   ```
5. Install dependencies:
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
6. Start the server:
   ```powershell
   python app.py
   ```
7. Open Chrome at **http://127.0.0.1:5000**.

## Demo controls
- **Run sensor scan** adds a new synthetic observation.
- **Generate forecast** refreshes the model forecast.
- **Create intervention** saves a recommended action to SQLite.
- Mark an intervention as **Completed** to create a demo post-action observation and calculate an observed before/after change.
- Use the incident queue to inspect high-risk records.

## API endpoints
- `GET /api/overview`
- `GET /api/readings?limit=40`
- `POST /api/scan`
- `GET /api/forecast`
- `GET /api/hotspots`
- `GET /api/interventions`
- `POST /api/interventions`
- `PATCH /api/interventions/<id>/complete`
- `GET /api/incidents`
- `GET /api/source-analysis`

## Model and data notes
The app generates a deterministic synthetic dataset for a reproducible local demo. The Random Forest model predicts PM2.5 from recent pollutant, weather and activity features. Isolation Forest flags unusual observations. Source contributions are indicative heuristic scores based on demo features; they are **not** measured emissions, validated causal attribution, or official source-apportionment results.

For a real deployment, replace the demo generator with calibrated sensor feeds and authoritative data sources, add authentication/authorization, sensor QA/QC, model validation on held-out real observations, monitoring, HTTPS and operational safety controls. The misting actuator is represented as a recommendation/status workflow only; no physical device is controlled.

## Project structure
```text
AERONEXIS/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   └── .gitkeep
├── aerono/
│   ├── __init__.py
│   ├── database.py
│   ├── demo_data.py
│   └── intelligence.py
├── templates/
│   └── index.html
└── static/
    ├── css/styles.css
    └── js/app.js
```
