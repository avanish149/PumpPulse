"""Source-preserving, region-specific groundwater and solar replay inputs."""
from pathlib import Path
import os, hashlib
import pandas as pd
import numpy as np

GW_NAME='bengaluru_urban_groundwater_hourly_interpolated.csv'
SOLAR_NAME='POWER_Point_Hourly_20240101_20251201_013d01N_077d62E_LST.csv'
_nearby=Path(__file__).resolve().parent.parent
_default_data=_nearby if (_nearby/GW_NAME).is_file() else Path.home()/'Downloads'/'el sem 3'
DATA_DIR=Path(os.environ.get('PUMPPULSE_DATA_DIR',str(_default_data)))
NOTES=[
 'Groundwater timestamps assumed IST; depths are metres below ground. Hisar and Delhi signed readings use the user-confirmed below-ground convention; raw readings are retained.',
 'Solar extraction points are regional proxies, not sensors at each well. Horizontal irradiance approximates array-plane input.',
 'Quarterly manual records produce seasonal interpolation scenarios, not measured hourly groundwater dynamics. Telemetry interpolation is limited to gaps of 6 hours.',
 'Zero, non-finite and depths over 500 m are excluded from replay without altering the source. Invalid coordinates disable the affected station.',
 'Conceptual pump specifications, installation, drawdown and stress are uncalibrated assumptions.',
 'Half-hour dynamics start at rest at the selected replay start. State carries across days; changing start date changes initial conditions.'
]
DATASETS=[
 dict(id='bengaluru',name='Bengaluru',state='Karnataka',groundwater=GW_NAME,solar=SOLAR_NAME,
      solar_lat=13.0122,solar_lon=77.617,solar_offset=30,max_gap_hours=1,
      sampling='Supplied hourly measured/interpolated series',depth_convention='Positive metres below ground (assumed)'),
 dict(id='hisar',name='Hisar',state='Haryana',groundwater='hisar_groundwater_hourly_reconstructed.csv',
      solar='POWER_Point_Hourly_20210101_20251231_029d15N_075d72E_UTC.csv',solar_lat=29.1492,solar_lon=75.7217,
      solar_offset=330,max_gap_hours=6,sampling='Six-hourly observations; unassigned reconstruction rows quarantined',
      depth_convention='Signed below-ground readings converted to positive depth (user confirmed)'),
 dict(id='chandigarh',name='Chandigarh',state='Chandigarh',groundwater='gwl_manual_quarterly_cgwb_ch_2021_2025.csv',
      solar='POWER_Point_Hourly_20210101_20251231_030d73N_076d78E_UTC.csv',solar_lat=30.7333,solar_lon=76.7794,
      solar_offset=330,max_gap_hours=366*24,sampling='Quarterly manual observations; seasonal interpolation scenario',
      depth_convention='Positive metres below ground (assumed)'),
 dict(id='delhi',name='Delhi',state='Delhi',groundwater='gwl_tel_6_hourly_delhi_sw_gw_dl_2021_2025.csv',
      solar='POWER_Point_Hourly_20210101_20251231_028d61N_077d21E_UTC (1).csv',solar_lat=28.6139,solar_lon=77.209,
      solar_offset=330,max_gap_hours=6,sampling='Six-hourly telemetry; bounded interpolation between valid readings',
      depth_convention='Signed below-ground readings converted to positive depth (user confirmed)')
]

def read_solar(path,offset_minutes):
 """POWER headers vary with the selected parameters; locate the table header."""
 with path.open(encoding='utf-8-sig') as stream:
  header=next((i for i,line in enumerate(stream) if line.startswith('YEAR,MO,DY,HR,')),None)
 if header is None:raise ValueError('Missing NASA POWER table header: '+path.name)
 s=pd.read_csv(path,skiprows=header)
 time=pd.to_datetime(s[['YEAR','MO','DY','HR']].rename(columns={'YEAR':'year','MO':'month','DY':'day','HR':'hour'}))
 series=pd.Series(pd.to_numeric(s.ALLSKY_SFC_SW_DWN,errors='coerce').values,index=time+pd.Timedelta(minutes=offset_minutes)).sort_index()
 if series.index.has_duplicates:raise ValueError('Duplicate solar timestamps: '+path.name)
 return series.where(np.isfinite(series)&(series>=0))

def supported_segments(g,gap_hours):
 valid=g['Ground Water Level'].between(0,500,inclusive='right') & np.isfinite(g['Ground Water Level'])
 breaks=(~valid)|(~valid.shift(fill_value=False))|(g.time.diff()>pd.Timedelta(hours=gap_hours))
 return [(block.time.iloc[0],block.time.iloc[-1]) for _,block in g[valid].groupby(breaks.cumsum()[valid]) if len(block)>1]

class DataStore:
 def __init__(self,data_dir=None):
  self.data_dir=Path(data_dir) if data_dir is not None else DATA_DIR
  self.paths=[];self.sources=[];self.stations=[];self.datasets=[]
  self.frames={};self.solars={};self.regions={}
  for config in DATASETS:
   gp,sp=self.data_dir/config['groundwater'],self.data_dir/config['solar']
   if not gp.is_file() or not sp.is_file():
    if config['id']=='bengaluru':raise ValueError('Missing data file: '+str(gp if not gp.is_file() else sp))
    continue  # Preserve compatibility with older two-file installations.
   solar=read_solar(sp,config['solar_offset'])
   raw=pd.read_csv(gp,dtype={'Station Code':str},low_memory=False)
   paths=[gp,sp];sources=[dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths]
   self.paths.extend(paths);self.sources.extend(sources)
   audit=dict(id=config['id'],name=config['name'],state=config['state'],source_rows=len(raw),
              groundwater_file=gp.name,solar_file=sp.name,sampling=config['sampling'],
              depth_convention=config['depth_convention'],sources=sources,quarantined_rows=0)
   if config['id']=='bengaluru':
    frame=raw.copy();frame['time']=pd.to_datetime(frame['Monitoring Date'],errors='raise')
    frame['raw_groundwater_level_m']=pd.to_numeric(frame['Ground Water Level'],errors='coerce')
    frame['Ground Water Level']=frame.raw_groundwater_level_m
    if frame.duplicated(['Station Code','time']).any():raise ValueError('Duplicate groundwater station/time records')
   else:
    level=next(c for c in raw if c.startswith('Groundwater Level'))
    # Hisar's reconstructed rows lack station IDs and coordinates. Do not guess
    # which well they belong to: replay uses identified observation anchors.
    identified=raw.Station.notna()&raw.Latitude.notna()&raw.Longitude.notna()
    audit['quarantined_rows']=int((~identified).sum());frame=raw.loc[identified].copy()
    frame['time']=pd.to_datetime(frame['timestamp'] if 'timestamp' in frame else frame['Data Acquisition Time'],
                                 format='mixed',dayfirst='timestamp' not in frame,errors='coerce')
    frame['raw_groundwater_level_m']=pd.to_numeric(frame[level],errors='coerce')
    frame['Ground Water Level']=frame.raw_groundwater_level_m.abs() if config['id'] in ('hisar','delhi') else frame.raw_groundwater_level_m
    frame['Station Code']=[config['id']+'-'+hashlib.sha256((str(n)+'|'+str(lat)+'|'+str(lon)).encode()).hexdigest()[:12]
                           for n,lat,lon in zip(frame.Station,frame.Latitude,frame.Longitude)]
    frame['Data Status']='Observed manual quarterly' if config['id']=='chandigarh' else 'Observed telemetry'
   audit['invalid_timestamp_rows']=int(frame.time.isna().sum());frame=frame[frame.time.notna()].copy()
   frame['Ground Water Level']=frame['Ground Water Level'].where(frame['Ground Water Level'].between(0,500,inclusive='right'))
   audit['invalid_depth_rows']=int(frame['Ground Water Level'].isna().sum())
   audit['duplicate_rows']=int(frame.duplicated(['Station Code','time']).sum())
   conflicts=frame.groupby(['Station Code','time'])['Ground Water Level'].transform('nunique')>1
   audit['conflicting_duplicate_rows']=int(conflicts.sum());frame.loc[conflicts,'Ground Water Level']=np.nan
   frame=frame.drop_duplicates(['Station Code','time']).sort_values(['Station Code','time'])
   self.solars[config['id']]=solar;self.regions[config['id']]=dict(config,sources=sources,audit=audit)
   for key,g in frame.groupby('Station Code'):
    g=g.sort_values('time').copy();a=g.iloc[0];lat,lon=float(a.Latitude),float(a.Longitude)
    coords=bool(np.isfinite(lat) and np.isfinite(lon) and 6<=lat<=38 and 68<=lon<=98)
    valid=g['Ground Water Level'].notna();observed=g['Data Status'].str.startswith('Observed',na=False)
    ranges=[]
    for lo,hi in supported_segments(g,config['max_gap_hours']):
     lo=max(lo,solar.index.min());hi=min(hi,solar.index.max()+pd.Timedelta(minutes=30))
     first=lo.ceil('D');last=(hi+pd.Timedelta(minutes=30)).floor('D')-pd.Timedelta(days=1)
     if first<=last:ranges.append(dict(start=str(first.date()),end=str(last.date())))
    self.frames[key]=g
    station=dict(id=key,name='Bengaluru well '+key if config['id']=='bengaluru' else config['name']+' · '+str(a.Station),
                 region=config['id'],region_name=config['name'],state=config['state'],sampling=config['sampling'],
                 latitude=lat if coords else None,longitude=lon if coords else None,coordinates_valid=coords,
                 distance_km=round(111*np.hypot(lat-config['solar_lat'],(lon-config['solar_lon'])*np.cos(np.radians(config['solar_lat']))),2) if coords else None,
                 start=str(g.time.min().date()),end=str(g.time.max().date()),rows=len(g),observed_anchors=int((observed&valid).sum()),
                 invalid_depth_rows=int((~valid).sum()),coverage_ranges=ranges,first_complete_day=ranges[0]['start'] if ranges else None,
                 last_complete_day=ranges[-1]['end'] if ranges else None,replay_available=bool(ranges and coords),depth_convention=config['depth_convention'])
    if not station['replay_available']:
     station['replay_unavailable_reason']='Invalid source coordinates; retained in inventory, excluded from map and replay.' if not coords else 'No complete day supported by valid groundwater anchors and regional solar data.'
    self.stations.append(station)
   audit['stations']=sum(s['region']==config['id'] for s in self.stations)
   audit['replayable_stations']=sum(s['region']==config['id'] and s['replay_available'] for s in self.stations)
   self.datasets.append(audit)
  self.stations.sort(key=lambda s:(list(self.regions).index(s['region']),s['distance_km'] if s['distance_km'] is not None else float('inf'),s['id']))
  # Existing integrations and regression tests can still access Bengaluru inputs.
  self.gw=pd.concat([self.frames[s['id']] for s in self.stations if s['region']=='bengaluru'],ignore_index=True)
  self.solar=self.solars['bengaluru']

 def prepare(self,station,start,end):
  s=next((s for s in self.stations if s['id']==station),None)
  if s is None:raise ValueError('Unknown dataset station')
  if not s['replay_available']:raise ValueError(s['replay_unavailable_reason'])
  config=self.regions[s['region']];g=self.frames[station].set_index('time')
  a=pd.Timestamp(start);b=pd.Timestamp(end)+pd.Timedelta(days=1)
  if not (1<=(b-a).days<=90):raise ValueError('Select 1 to 90 inclusive days')
  if not any(a>=pd.Timestamp(r['start']) and b-pd.Timedelta(days=1)<=pd.Timestamp(r['end']) for r in s['coverage_ranges']):
   raise ValueError('Dates exceed supported coverage or cross missing/invalid groundwater data. Choose one listed complete-day coverage window.')
  ix=pd.date_range(a,b,freq='30min',inclusive='left')
  w=g['Ground Water Level'].reindex(g.index.union(ix)).sort_index().interpolate(method='time',limit_area='inside').reindex(ix)
  solar=self.solars[s['region']].reindex(ix,method='ffill',tolerance=pd.Timedelta(minutes=30))
  if not np.isfinite(w).all() or not np.isfinite(solar).all() or (w<=0).any() or (w>500).any() or (solar<0).any():
   raise ValueError('Missing or invalid inputs in selected dates; no extrapolation permitted')
  interpolation='Seasonal interpolation between quarterly manual anchors (scenario, not hourly observations)' if s['region']=='chandigarh' else 'Interpolated between telemetry observations (maximum 6-hour gap)'
  status=g['Data Status'].reindex(ix).fillna(interpolation if s['region']!='bengaluru' else 'Additional half-hour interpolation')
  observed=status.str.startswith('Observed',na=False)
  inputs=pd.DataFrame(dict(timestamp_IST=ix,groundwater_depth_m_assumed=w.values,groundwater_provenance=status.values,
                           groundwater_raw_level_m=g.raw_groundwater_level_m.reindex(ix).values,groundwater_region=s['region'],solar_mean_W_m2=solar.values))
  alignment='POWER LST UTC+5 swath shifted +30 min to IST' if s['region']=='bengaluru' else 'POWER UTC timestamps shifted +05:30 to IST'
  meta=dict(station=s,start=start,end=end,days=(b-a).days,timezone='Asia/Kolkata',time_step_minutes=30,
            observed_hourly_anchors=int(observed.sum()),observed_anchors=int(observed.sum()),
            supplied_hourly_values=int(g.index.isin(ix).sum()),input_steps=len(ix),groundwater_sampling=config['sampling'],
            groundwater_depth_convention=config['depth_convention'],solar_time_alignment=alignment+'; hourly values held for two half-hour bins, assumed beginning at labelled hour.',
            solar_units='Hourly Wh/m2 / 1 hour = mean W/m2',solar_point=dict(latitude=config['solar_lat'],longitude=config['solar_lon']),
            sources=config['sources'],dataset_audit=config['audit'],assumptions=NOTES)
  return inputs,meta
