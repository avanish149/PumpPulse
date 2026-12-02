# Weather forecasts and future pump planning

Open **Policies & Schedule → Hourly schedule → Upcoming weather & pump plan**.
Select the station and pump installation in Pump & Setup, then choose tomorrow,
two days ahead or three days ahead. **Fetch forecast & plan pumping** contacts
Open-Meteo and produces a 24-hour simulated plan using the draft configuration.
No historical experiment needs to be loaded first. There are still seven tabs.

## What is connected

- On-demand weather forecasts at the selected station's coordinates from the
  [Open-Meteo Forecast API](https://open-meteo.com/en/docs).
- Forecast shortwave radiation drives solar power in the existing pump model.
- Temperature, cloud cover and precipitation probability are displayed as context.
  They do not automatically modify irrigation demand, groundwater, or the existing
  efficiency assumptions. This integration uses provider forecasts; it does not
  train or validate a new meteorological prediction model.
- Every result shows station coordinates, provider grid coordinates and retrieval
  time. A ten-minute cache avoids repeated provider requests. Plans are snapshots;
  fetch again to update them. No unattended polling or pump actuation is added.

## Groundwater and installation assumptions

There is no live groundwater sensor or groundwater prediction model. Enter a
positive scenario depth, or leave it blank to use the station's latest valid
supplied historical depth. The date and value are displayed prominently. For
Bengaluru well 010203 the supplied last reading is 10.735 m on 21 March 2025;
using that value in a current forecast is an assumption, not a current observation.
Other stations use their own valid data. No source CSV is modified.

Each requested future day starts at rest with zero additional modelled drawdown
and zero daily water delivery. Groundwater baseline is held constant while the
existing simulated pumping drawdown still evolves. Days are independent rather
than a continuous three-day or current-state forecast. Intake compatibility,
surface-pump suction lift and configuration bounds retain existing validation.
Forecasts and conceptual stress scores do not establish field safety or lifespan.

## Time alignment

The API requests Unix timestamps with `timezone=Asia/Kolkata`. Unix timestamps
are interpreted in UTC and converted to IST once. Open-Meteo defines hourly
shortwave radiation in W/m² as the mean over the **preceding** hour. The label is
therefore shifted back one hour before holding the value across its two half-hour
simulation steps. The final 23:00–24:00 interval uses the next midnight's value.
Missing, negative or non-finite solar values fail validation; they are not replaced
with sunshine or zero. Provider grid location is disclosed separately from the well.

## Outputs and persistence

The forecast panel shows delivery, target shortfall, energy, relative stress,
low-water-risk hours, grouped policy windows, hourly weather and selected actions.
The existing four-policy engine and hourly replanning logic are reused. If no
policy meets demand with zero low-water risk, the planner reports a fallback and
the resulting shortfall; it does not claim a feasible winner.

Forecast plans are saved in a separate SQLite `weather_plans` table. Historical
experiments, replay timelines, exports and historical planner results are unchanged.
CSV exports include 24 hourly rows. JSON exports include the saved provider
response and hash, retrieval time, inputs, configuration, all four policy summaries,
executed plan, trace and assumptions.

- `POST /api/weather-plans`: `station_id`, optional `config`, `days_ahead` (1–3),
  optional `groundwater_depth_m` (>0 and ≤500).
- `GET /api/weather-plans/{id}`: retrieve the saved snapshot.
- `GET /api/weather-plans/{id}/schedule.csv`: export the hourly schedule.
- Network/provider failures return HTTP 502 with a visible explanation. Existing
  historical replay still operates offline. No fabricated forecast is substituted.

## Verification

Seven weather unit tests cover preceding-hour/midnight alignment, missing data,
historical versus manual groundwater reference, day-three planning, energy limits,
invalid requests before network access, offline failures and separate persistence.
HTTP regression checks cover the historical application with updated capabilities.
Browser checks use real provider responses for Bengaluru tomorrow and Hisar three
days ahead with a 12 m scenario depth, and verify tables, exports and error-free UI.
