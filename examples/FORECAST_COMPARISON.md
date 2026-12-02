# Bengaluru forecast comparison

This is a paired **forecast-scenario simulation**, not a measured improvement in
field energy efficiency. Reproduce without network access or a saved-run database:

```sh
python examples/compare_forecast.py
```

The JSON snapshot supplies the forecast for 3 December 2026 at Bengaluru well
010203, retrieved on 2 December. Both runs use the same forecast radiation, fixed
10.735 m groundwater scenario (historical reading from 21 March 2025), configuration,
36,000 L target and at-rest initial state. The comparator is P3 alone, which uses
current inputs and delivery feedback. The weather-aware hourly planner can inspect
the remaining forecast and switch policies. The old historical look-ahead planner
already used the same replanning algorithm; this comparison does not isolate the
value of forecasting accuracy from the choice of control algorithm.

| Measure | P3 alone | Forecast-aware planner |
|---|---:|---:|
| Demand fulfilment | 97.07% | 99.79% |
| Water delivered | 34,944.99 L | 35,924.13 L |
| Shortfall | 1,055.01 L | 75.87 L |
| Electrical energy | 7.2457 kWh | 8.6207 kWh |
| Water productivity | 4,822.86 L/kWh | 4,167.19 L/kWh |
| Relative stress | 4.16415 u | 5.32665 u |
| Low-water-risk hours | 0 | 0 |

Demand fulfilment improves by **2.72 percentage points** and shortfall falls by
**92.81%**. Energy increases **18.98%**, relative stress increases **27.92%**, and
water per kWh falls **13.59%**. Neither run fully meets the target.

Suggested statement:

> For the Bengaluru forecast scenario, Phase 2's P3 controller fulfilled 97.07%
> of daily demand. With forecast-aware planning, fulfilment increased to 99.79%,
> an improvement of 2.72 percentage points. The unmet water requirement decreased
> by 92.81%, at the cost of 18.98% higher energy consumption.

Do not call 97.07% and 99.79% energy-conversion efficiencies. Actual forecasting
benefit requires frozen forecasts evaluated against independently realised weather
over multiple days and sites. The earlier January 2025 P3-versus-P0 percentages
are a separate historical comparison and must not be attributed to weather integration.
