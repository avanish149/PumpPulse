# Multi-region dataset integration

The application now connects Bengaluru, Hisar, Chandigarh and Delhi. All four
regions use the same simulation engine, seven-tab dashboard, half-hour timeline,
hourly planner, uncertainty experiments and CSV/JSON exports. Original source
CSVs are copied byte-for-byte and remain immutable. Old saved experiments retain
their original inputs and outputs; create a new run to use the new data loader.

## Source inventory

| Region | Source stations | Replayable | Input handling |
|---|---:|---:|---|
| Bengaluru | 36 | 35 | Existing hourly series and labels; numerical baseline unchanged |
| Hisar | 17 | 17 | Identified six-hourly observations; bounded interpolation |
| Chandigarh | 29 | 23 | Quarterly manual anchors; explicitly seasonal interpolation scenarios |
| Delhi | 96 | 30 | Valid six-hourly telemetry segments; zero/outlier barriers |
| Total | 178 | 105 | Only supported complete-day date windows can run |

These counts describe available replay dates, not validation of the source's
physical accuracy. The station inventory retains unavailable stations and their
reasons. Names are not merged merely because their coordinates match: deep and
shallow monitoring points can occupy the same location. New station IDs are
stable hashes of region, source name and coordinates; Bengaluru IDs are unchanged.

## Important source findings

- Hisar has 156,587 rows, but all 133,697 rows labelled `reconstructed` lack station
  names and coordinates. They cannot be safely attached to a particular well.
  They remain in the preserved CSV and are counted as quarantined in the dataset
  audit. Replay uses the 22,890 identified observed records. It computes its own
  interpolation between adjacent valid observations no more than six hours apart.
- The user confirmed on 2 December 2026 that negative Hisar and Delhi readings
  represent metres below ground. Their magnitudes are used as positive depths.
  The original signed readings are exported at exact source timestamps in
  `groundwater_raw_level_m`; computed timesteps have no invented raw reading.
- Delhi has many zero readings, out-of-range depths and an invalid coordinate
  (for example longitude 77120175). Zero/non-finite/depths above 500 m are
  excluded under the existing simulator's positive-depth domain. They are not
  replaced with guessed water levels. Invalid coordinates are not repaired or
  plotted; those stations cannot run. Geographic validity does not certify that
  otherwise plausible source coordinates are accurate.
- Chandigarh has 201 manual readings covering January 2021 to January 2024,
  despite the filename ending in 2025. A repeated identical record collapses to
  one anchor. Distinct station names remain distinct. Conflicting duplicate
  depths would create an invalid barrier. No extrapolation is used.

## Alignment and interpolation

Groundwater times are assumed IST; this is explicitly shown in run assumptions.
The new regional NASA POWER files explicitly identify UTC timestamps. These are
shifted +05:30 to IST. The legacy Bengaluru POWER file retains its original
+00:30 conversion from the UTC+5 local-solar-time swath. Each region has its own
solar extraction point. No new station receives Bengaluru sunlight.

POWER preamble lengths vary with the selected parameters, so the CSV table header
is located rather than using a fixed skip-row count. Hourly Wh/m² divided by one
hour is treated as mean W/m², held over two half-hour bins. Missing or negative
irradiance values are not converted to zero; affected replays fail validation.
Extra temperature, humidity and wind columns are preserved in the raw files but
do not change the existing efficiency model or act as sensor measurements.

Telemetry interpolation is allowed only between adjacent valid records separated
by at most six hours. Bengaluru retains its hourly limit. Missing or invalid
observations split coverage. Manual quarterly observations allow interpolation
only between adjacent valid anchors up to 366 days apart, a declared seasonal
scenario assumption. Such replays do not establish measured hourly groundwater
variation or pump-induced aquifer response. All interpolated steps are labelled.

Only complete days inside supported segments and solar coverage are offered.
Changing region or well selects a supported date window and caps a run at 90
days. A separate window selector handles discontinuous coverage. Requests that
bridge unsupported intervals are rejected by the backend, independently of UI.

## Use

1. Open **India Atlas** and select one of the four region markers or the region menu.
2. Select a replayable station; use zoom and station-name search to find wells.
3. Open **Pump & Setup**. Choose a supported date window and set the desired dates.
4. Run all policies; inspect Simulation, Policies & Schedule and Results & Validation.
5. Reports shows each region's inventory and quality findings. A saved run records
   only its applicable groundwater/solar source hashes, location and conventions.

`GET /api/stations` includes region and coverage metadata and the dataset audit.
`GET /api/datasets` exposes the source inventory without a simulation.

## Verification

`test_multiregion.py` checks source counts/quarantine, signed depth conversion,
UTC-to-IST bin alignment, quarterly provenance, invalid-data and gap rejection,
and each new region's policies, 19:00 state, hourly plan and uncertainty analysis.
The existing Bengaluru numerical regression and model parameter checks remain.
The station coverage test exercises all 105 replayable stations. HTTP and browser
checks cover the shared original and main entries, maps and selectors, all seven
tabs, regional source exports and saved results.

The paper's original Bengaluru results remain historical single-site results;
adding datasets does not turn those percentages into measured multi-site savings.
