"""On-demand weather forecasts with explicit groundwater scenario assumptions."""
import copy, hashlib, json, math, threading, time, uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError
import numpy as np
import pandas as pd
from service import connect, simulate, validate
from recommendations import recommend

IST=timezone(timedelta(hours=5,minutes=30))
PROVIDER_URL='https://api.open-meteo.com/v1/forecast'
PROVIDER_DOCS='https://open-meteo.com/en/docs'
_cache={}
_lock=threading.Lock()

class WeatherUnavailable(RuntimeError):pass

def fetch_forecast(latitude,longitude):
 key=(float(latitude),float(longitude),datetime.now(IST).date())
 with _lock:
  cached=_cache.get(key)
  if cached and time.monotonic()-cached[0]<600:return copy.deepcopy(cached[1])
 params=dict(latitude=latitude,longitude=longitude,hourly='shortwave_radiation,temperature_2m,cloud_cover,precipitation_probability',timezone='Asia/Kolkata',timeformat='unixtime',forecast_days=5)
 url=PROVIDER_URL+'?'+urlencode(params)
 try:
  with urlopen(Request(url,headers={'User-Agent':'PumpPulse/1.2 (educational forecast planner)'}),timeout=20) as response:raw=response.read(4_000_001)
  if len(raw)>4_000_000:raise ValueError('Oversized provider response')
  data=json.loads(raw)
  if data.get('error'):raise ValueError(str(data.get('reason','Provider error')))
  if data.get('utc_offset_seconds')!=19800:raise ValueError('Unexpected forecast time zone')
  if data.get('hourly_units',{}).get('shortwave_radiation') not in ('W/m²','W/m2'):raise ValueError('Unexpected solar radiation units')
  if not isinstance(data.get('hourly',{}).get('time'),list):raise ValueError('Missing forecast timestamps')
 except (URLError,TimeoutError,OSError,ValueError,TypeError) as e:
  raise WeatherUnavailable('Weather forecast unavailable. Check the internet connection and try again; no synthetic forecast has been substituted. '+str(e)) from e
 snapshot=dict(fetched_at=datetime.now(timezone.utc).isoformat(),request_url=url,response_sha256=hashlib.sha256(raw).hexdigest(),response=data)
 with _lock:_cache[key]=(time.monotonic(),snapshot)
 return copy.deepcopy(snapshot)

def forecast_inputs(snapshot,day,depth):
 """Provider means are labelled at interval END; shift back before using two bins."""
 try:
  hourly=snapshot['response']['hourly']
  times=pd.to_datetime(hourly['time'],unit='s',utc=True).tz_convert('Asia/Kolkata')
  radiation=pd.to_numeric(pd.Series(hourly['shortwave_radiation']),errors='coerce')
  if len(times)!=len(radiation) or times.has_duplicates:raise ValueError('Invalid forecast time series')
  solar=pd.Series(radiation.values,index=times-pd.Timedelta(hours=1))
  first=pd.Timestamp(day).tz_localize('Asia/Kolkata')
  ix=pd.date_range(first,first+pd.Timedelta(days=1),freq='30min',inclusive='left')
  aligned=solar.reindex(ix,method='ffill',tolerance=pd.Timedelta(minutes=30))
  if not np.isfinite(aligned).all() or (aligned<0).any():raise ValueError('A complete day of solar radiation forecast is unavailable')
  rows=[]
  for hour in range(24):
   pos=times.get_indexer([first+pd.Timedelta(hours=hour+1)])[0]
   if pos<0:raise ValueError('Missing forecast hour')
   row=dict(hour_IST=f'{hour:02d}:00',solar_mean_W_m2=float(aligned.iloc[2*hour]))
   for field in ('temperature_2m','cloud_cover','precipitation_probability'):
    value=hourly.get(field,[None]*len(times))[pos]
    row[field]=float(value) if isinstance(value,(int,float)) and math.isfinite(value) else None
   rows.append(row)
 except (KeyError,TypeError,ValueError,IndexError) as e:raise WeatherUnavailable('Forecast cannot support this day: '+str(e)) from e
 inputs=pd.DataFrame(dict(timestamp_IST=ix.tz_localize(None),groundwater_depth_m_assumed=float(depth),groundwater_provenance='Constant groundwater scenario; not a live reading or forecast',solar_mean_W_m2=aligned.values))
 return inputs,rows

def weather_plan(store,payload,persist=True,now=None):
 if not isinstance(payload,dict) or set(payload)-{'station_id','config','days_ahead','groundwater_depth_m'}:raise ValueError('Use station_id, config, days_ahead and optional groundwater_depth_m')
 days=payload.get('days_ahead',1)
 if isinstance(days,bool) or not isinstance(days,int) or not 1<=days<=3:raise ValueError('Choose 1, 2 or 3 days ahead')
 station=next((s for s in store.stations if s['id']==payload.get('station_id')),None)
 if station is None:raise ValueError('Choose a dataset station')
 if not station['coordinates_valid']:raise ValueError('The selected station has invalid source coordinates')
 source=store.frames[station['id']];valid=source[source['Ground Water Level'].notna()]
 override=payload.get('groundwater_depth_m')
 if override is not None and (isinstance(override,bool) or not isinstance(override,(int,float)) or not math.isfinite(override) or not 0<override<=500):raise ValueError('Groundwater scenario depth must be greater than 0 and at most 500 m')
 if override is None and valid.empty:raise ValueError('No valid historical depth is available; enter a groundwater scenario depth')
 last=valid.sort_values('time').iloc[-1] if not valid.empty else None
 depth=float(override if override is not None else last['Ground Water Level'])
 current=(now or datetime.now(timezone.utc)).astimezone(IST);day=(current.date()+timedelta(days=days)).isoformat()
 validate(dict(station_id=station['id'],start=day,end=day,config=payload.get('config',{})))
 snapshot=fetch_forecast(station['latitude'],station['longitude']);inputs,weather=forecast_inputs(snapshot,day,depth)
 region=store.regions[station['region']]
 reference=dict(mode='User-entered scenario depth' if override is not None else 'Latest valid supplied historical depth held constant',depth_m=depth,source_timestamp_IST=None if override is not None else str(last['time']),live_sensor=False,groundwater_forecast=False)
 assumptions=[
  'Forecast scenario for a complete future day, not an observed operating result or an automatic pump command.',
  'Groundwater depth is held constant at the stated scenario reference; no live groundwater sensor or aquifer forecast is connected.',
  'Each forecast day starts at rest with zero additional modelled drawdown and zero delivered water; this is not the current physical pump state.',
  'Weather radiation is a forecast mean for the preceding hour: labels shift back one hour before half-hour simulation.',
  'Temperature, cloud cover and rain probability are contextual. Radiation drives solar power; rainfall does not automatically change demand or groundwater.',
  'Configured temperature, controller and wiring retention factors are unchanged. Pump and stress models remain uncalibrated.'
 ]
 metadata=dict(station=station,start=day,end=day,days=1,timezone='Asia/Kolkata',time_step_minutes=30,input_mode='weather_forecast_scenario',groundwater_reference=reference,sources=[region['sources'][0],dict(provider='Open-Meteo',url=snapshot['request_url'],sha256=snapshot['response_sha256'])],assumptions=assumptions)
 class ForecastStore:
  def prepare(self,station_id,start,end):return inputs.copy(),copy.deepcopy(metadata)
 exp=simulate(ForecastStore(),dict(station_id=station['id'],start=day,end=day,config=payload.get('config',{})),save=False)
 plan=recommend(exp,dict(date=day),persist=False)
 for row,wx in zip(plan['schedule'],weather):row.update({k:v for k,v in wx.items() if k!='hour_IST'})
 plan.update(id=str(uuid.uuid4()),version='weather-plan-1.0',input_mode='weather_forecast_scenario',station=station,forecast_fetched_at=snapshot['fetched_at'],provider='Open-Meteo',provider_docs=PROVIDER_DOCS,provider_grid=dict(latitude=snapshot['response'].get('latitude'),longitude=snapshot['response'].get('longitude')),groundwater_reference=reference,assumptions=assumptions,baseline_summary=exp['summary'],inputs=exp['inputs'],forecast_snapshot=snapshot,created=datetime.now(timezone.utc).isoformat(),method='Forecast-driven scenario planning. Compare four remaining-day policy rollouts, execute the next simulated hour and replan. Groundwater uses the stated constant-depth scenario. Full demand and zero low-water-risk hours qualify a policy; minimise stress then energy among feasible choices. If none qualifies, prioritise protection then shortfall. The day starts at rest. Not a field-validated control command or a proven global optimum.')
 plan.pop('experiment_id',None)
 plan['warm_start_policy']='At rest at forecast-day start'
 if persist:
  with connect() as db:
   db.execute('CREATE TABLE IF NOT EXISTS weather_plans (id TEXT PRIMARY KEY, created TEXT, result TEXT)')
   db.execute('INSERT INTO weather_plans VALUES (?,?,?)',(plan['id'],plan['created'],json.dumps(plan,allow_nan=False)))
 return plan

def load_weather_plan(identifier):
 with connect() as db:
  db.execute('CREATE TABLE IF NOT EXISTS weather_plans (id TEXT PRIMARY KEY, created TEXT, result TEXT)')
  row=db.execute('SELECT result FROM weather_plans WHERE id=?',(identifier,)).fetchone()
 return json.loads(row[0]) if row else None
