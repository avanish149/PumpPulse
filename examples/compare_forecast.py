"""Reproduce the Bengaluru forecast-scenario comparison offline.

Run from the repository root: python examples/compare_forecast.py
"""
from pathlib import Path
import json, math, sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'PumpPulse-backend'))
from weather import forecast_inputs
from engine import run
from recommendations import recommend

example=json.loads((Path(__file__).parent/'forecast-bengaluru-20261203.json').read_text(encoding='utf-8'))
inputs,_=forecast_inputs(example['forecast_snapshot'],example['forecast_date'],example['groundwater_reference']['depth_m'])
config=example['config'];target=config['daily_target_L']
baseline=run(inputs,3,config)
source=inputs.copy();source['timestamp_IST']=source.timestamp_IST.dt.strftime('%Y-%m-%dT%H:%M:%S+05:30')
experiment=dict(id='offline-forecast-comparison',inputs=json.loads(source.to_json(orient='records')),config=config,summary=[{'policy':'P3'}],half_hourly=[],metadata={'sources':[]})
plan=recommend(experiment,{'date':example['forecast_date']},persist=False)
def metrics(water,energy,stress,risk):
 return dict(water_L=water,energy_kWh=energy,stress_u=stress,low_water_risk_hours=risk,
             demand_fulfilment_pct=100*min(target,water)/target,shortfall_L=max(0,target-water),
             water_productivity_L_per_kWh=water/energy,useful_delivery_L_per_kWh=min(water,target)/energy)
old=metrics(float(baseline.water_L.sum()),float(baseline.energy_kWh.sum()),float(baseline.wear_u.sum()),float(baseline.low_water_risk_hours.sum()))
new=metrics(plan['summary']['water_L'],plan['summary']['energy_kWh'],plan['summary']['wear_u'],plan['summary']['low_water_risk_hours'])
for phase,result in [('phase2_P3',old),('forecast_aware_planner',new)]:
 for key,value in result.items():
  if not math.isclose(value,example['expected'][phase][key],rel_tol=1e-9,abs_tol=1e-7):
   raise AssertionError(f'{phase}.{key}: expected {example["expected"][phase][key]}, got {value}')
print(json.dumps(dict(forecast_date=example['forecast_date'],phase2_P3=old,forecast_aware_planner=new,
                     demand_gain_percentage_points=new['demand_fulfilment_pct']-old['demand_fulfilment_pct'],
                     relative_change_pct={key:100*(new[key]-value)/value if value else None for key,value in old.items()},
                     interpretation=example['interpretation']),indent=2))
