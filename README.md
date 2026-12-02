# PumpPulse

A local, data-driven educational simulator for solar-powered irrigation pumps. Compare water delivery, electrical energy and relative operating stress using groundwater records and matching historical solar inputs for Bengaluru, Hisar, Chandigarh and Delhi.

## Features

- Python backend with validated dataset loading and half-hour timeline alignment.
- Dataset-linked 3D pump and well section with date/time playback.
- Four operating policies, including demand-aware control.
- Hour-by-hour policy recommendations with a continuous simulated pump state.
- Paired, seeded uncertainty experiments.
- Saved local experiments and CSV/JSON exports.
- Unified original dashboard: seven main tabs share the backend, with seven conceptual pump models.

## Run locally

Requires Python 3.12 or later. From the repository root:

~~~sh
python -m venv .venv
~~~

Activate the environment (Windows: .venv\Scripts\activate; macOS/Linux: source .venv/bin/activate), then:

~~~sh
python -m pip install -r PumpPulse-backend/requirements.txt
python PumpPulse-backend/server.py
~~~

Open http://127.0.0.1:8765/demo#home for the integrated original dashboard. The root URL serves the same application. On Windows, after dependencies are installed, Start PumpPulse.cmd starts the backend and opens the original entry.

Select a well and dates, run all policies, and explore the timeline. The pilot request in examples/bengaluru-pilot.json reproduces the first Bengaluru study. A new SQLite database is created locally; personal saved experiments are not distributed.

## Data

The original CSV files are included beside the backend. Bengaluru, Hisar, Chandigarh and Delhi groundwater and their regional NASA POWER files are connected (178 stations; 105 with supported replay dates). Other regional datasets are retained as inactive project inputs; Nashik is excluded from the active simulation and its supplied file identifies its records as synthetic.

Groundwater timestamps are assumed IST and positive values are provisionally interpreted as depth below ground. Original observed/interpolated labels are preserved. Confirm source conventions before field conclusions. New regional solar files use UTC and are shifted +05:30 to IST; Bengaluru retains its LST alignment. Signed Hisar/Delhi depths use the user-confirmed below-ground convention. Quarterly Chandigarh replays are labelled seasonal interpolation scenarios. Source hashes are recorded with runs.

The report PDF describes the original educational dashboard and predates the backend additions. PumpPulse-backend/README.md documents the current equations, API, policies, time alignment and model limits.

## Tests

~~~sh
cd PumpPulse-backend
python -m unittest test_backend test_unified_frontend test_parameters test_uncertainty_diagnostics test_multiregion test_weather -v
~~~

HTTP checks additionally require a running server; they create their own known-date experiment:

~~~sh
python test_http.py
~~~

## Interpretation

Pump specifications, drawdown response and stress coefficients are illustrative. No manufacturer-calibrated head-flow curve or field-validated pump-life model is supplied. Hourly recommendations use historical look-ahead and are not weather forecasts or proven global optima. All original navigation pages now use the unified backend. On-demand Open-Meteo forecasts now support a separate future-day pump plan. Physical sensor feeds and bearing recordings remain unavailable. Groundwater for the future plan is an explicit constant-depth scenario, not a forecast. See [the integration map](PumpPulse-backend/INTEGRATION.md) for the page-by-page connections.

The server binds to localhost and is intended for local presentation and experimentation. It is not a public production deployment.

## Parameter verification

See [the parameter audit](PumpPulse-backend/PARAMETER_AUDIT.md) for all 18 numeric fields, model/timeline controls, five uncertainty settings, fixed specifications, limits and corrections. The expanded suite has 26 passing tests. Well 010317 has only six records and is unavailable for complete-day replay; 35 of the 36 source wells are replayable. Engine 1.1 adds fixed-speed P2 handling and a no-water stop at an uncovered intake. Existing saved results keep their original engine version; run again to apply changes.

## Navigation

The dashboard has seven main tabs: Overview, India Atlas, Pump & Setup, Simulation, Policies & Schedule, Results & Validation, and Reports. Related tools are grouped into section links. Standalone Live Monitoring, Bearing Analysis and Fleet Intelligence pages have been removed. Saved runs are in Overview and Reports. See PumpPulse-backend/NAVIGATION.md for the current workflow.

## New datasets

See [dataset integration](PumpPulse-backend/DATASET_INTEGRATION.md) for supported date windows, source quarantine, depth conventions, UTC alignment and limitations. Hisar reconstruction rows without station identity are excluded from replay; identified observations are used. Reports shows the full inventory and quality audit.

## Weather-based future planning

Open Policies & Schedule → Hourly schedule and select **Fetch forecast & plan pumping**. Plan tomorrow or up to three days ahead using the draft setup. Enter a groundwater scenario depth, or use the latest valid historical reading with its date shown. See [weather integration](PumpPulse-backend/WEATHER_FORECAST.md) for source, alignment, assumptions and exports.

## Team report and quantified example

The [combined project briefing](reports/PumpPulse_Progress_and_Forecast_Comparison.pdf) includes dataset integration, weather planning and the Bengaluru comparison. See [the comparison method and trade-off](examples/FORECAST_COMPARISON.md). Reproduce it offline with: python examples/compare_forecast.py. All 40 automated checks pass.
