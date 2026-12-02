# Current navigation

The interface is now consolidated into seven main tabs. See [NAVIGATION.md](NAVIGATION.md) for their sections and workflow. The table below describes the capabilities inherited from the earlier 16-page interface; Live Monitoring, Bearing Analysis and Fleet Intelligence no longer have standalone pages.

# Full original-dashboard backend integration

The original sidebar and the main entry now render the same application. There is no embedded second dashboard and no original client-side pump simulator loaded by either entry.

| Original page | Integrated data path |
|---|---|
| Mission Control | Backend station metadata and the loaded experiment summary |
| India Atlas | Restored offline India/state map, Bengaluru zoom with +/− controls, actual well coordinates, search, selection and quick-run to the twin |
| Station Details | Source coverage, coordinates and observation counts from the backend |
| Pump Model Explorer | Seven original conceptual models from /api/models; selection changes backend configuration |
| Mechanical Parameters Lab | Shared settings submitted to /api/simulations; invalid installations rejected |
| 3D Pump Twin | Shared backend timestep or the executed recommended schedule trace |
| Engineering Performance | Electrical/hydraulic power, head, flow and efficiencies from that same timestep |
| Live Monitoring | Same historical virtual state; no physical sensor feed is claimed |
| Forecast & Schedule | Historical hourly planner plus on-demand future weather scenario planner |
| Season Time Machine | Saved backend replay with daily chart and continuous timeline |
| Water-Life Ledger | Same trajectory, including policy switches, energy, stress components and reasons |
| Policy Arena | Four backend policy results from identical inputs |
| Trust Lab | Paired backend uncertainty trials and persisted results |
| Fleet Intelligence | Actual dataset stations and latest saved experiments; missing results remain empty |
| Bearing Analysis | Backend capability explicitly unavailable; synthetic fault traces removed |
| Evidence & Reports | Saved experiment settings, source hashes, provenance and CSV/JSON exports |

## Shared state

Navigating pages does not rerun the simulator or reset the selected experiment, model, timestamp or policy. Draft well/model changes require a new run. Outputs retain their saved configuration until that run succeeds.

Generate a recommendation on Forecast & Schedule and select **View recommended schedule in 3D**, or choose **Recommended schedule** in the twin. The pump, numeric state and ledger use the planner's executed trace, including cumulative water and drawdown across policy switches. A recommended day is distinct from the fixed-policy baseline comparison.

## Scope

The seven original designs have backend calculations but retain assumed specifications and conceptual geometry, not manufacturer curves. Surface designs reject groundwater lifts beyond the assumed 7 m suction limit. Open-Meteo weather forecasts are available on request; live IoT and vibration data remain unavailable. 35 wells have complete-day coverage; well 010317 has only six records and is disabled for replay. Active regions are Bengaluru, Hisar, Chandigarh and Delhi, each using its matching solar series. Nashik and the other older regional files remain inactive. See DATASET_INTEGRATION.md for coverage and source handling.

## Verification

26 unit/contract/parameter tests pass. Original P0-P2 pilot results are unchanged. HTTP checks cover both identical entry pages, seven-model metadata, compatibility rejection, source capability reporting, fleet data, saved experiments, timeline state, recommendations and uncertainty exports. Browser verification confirmed the original sidebar routes, model changes reaching the twin and engineering page, and recommended P2-to-P3 transitions in both 3D and the ledger.

The repository distribution excludes local saved experiments, databases, installation records and environment files. New saved experiments are created locally.

## Atlas and mechanical layout

India Atlas starts with the original offline India/state boundary geometry. Click Bengaluru/Karnataka or choose Bengaluru wells; +/− zoom around the selected well. Search IDs or select markers, then configure or run the selected well. Mechanical Parameters uses a full-width form with grouped pump/dataset, installation, schedule, pipe, efficiency and stress settings. The shared form moves between this page and the sidebar, retaining one set of input IDs and values. Geometry attribution is in static/vendor/INDIA_SOURCE.md.

## Multi-region update, 2 December 2026

India Atlas now has four region markers, regional station search and zoom. Pump & Setup has a region selector and supported-date-window selector. All seven tabs, policies, timeline, recommendations and exports use the selected region. There are 178 source stations and 105 replayable stations; other stations remain in the inventory with reasons. Source files and saved experiments are preserved.

## Weather update, 2 December 2026

Policies & Schedule now includes future-day weather scenario planning through Open-Meteo. Plans use the draft station/settings and explicit groundwater reference, start at rest and are saved separately from historical replay. Forecast plans have their own hourly table and CSV/JSON exports. Historical recommendations retain their original twin/replay path. See WEATHER_FORECAST.md.
