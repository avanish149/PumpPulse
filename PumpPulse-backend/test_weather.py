import json, tempfile, unittest
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch
from urllib.error import URLError
import pandas as pd
import service, weather

NOW=datetime(2026,12,2,12,tzinfo=timezone.utc)

def snapshot():
 times=pd.date_range('2026-12-02',periods=120,freq='h',tz='Asia/Kolkata')
 return dict(fetched_at=NOW.isoformat(),request_url='https://api.open-meteo.com/v1/forecast?fixture',response_sha256='fixture',response=dict(latitude=13.0,longitude=77.6,utc_offset_seconds=19800,hourly_units={'shortwave_radiation':'W/m²'},hourly=dict(time=(times.as_unit('s').asi8).tolist(),shortwave_radiation=[700 if 8<=(t.hour-1)%24<18 else 0 for t in times],temperature_2m=[25]*120,cloud_cover=[20]*120,precipitation_probability=[5]*120)))

class Store:
 stations=[dict(id='test',name='Test station',region='bengaluru',latitude=13.0,longitude=77.6,coordinates_valid=True)]
 frames={'test':pd.DataFrame({'time':pd.to_datetime(['2025-01-01','2025-03-21']),'Ground Water Level':[10.,12.]})}
 regions={'bengaluru':dict(sources=[dict(file='groundwater.csv',sha256='source')])}

class WeatherTests(unittest.TestCase):
 def test_preceding_hour_alignment_and_midnight(self):
  data=snapshot();data['response']['hourly']['shortwave_radiation']=list(range(120))
  inputs,rows=weather.forecast_inputs(data,'2026-12-03',12)
  self.assertEqual(inputs.iloc[0].solar_mean_W_m2,25)
  self.assertEqual(inputs.iloc[1].solar_mean_W_m2,25)
  self.assertEqual(inputs.iloc[46].solar_mean_W_m2,48)
  self.assertEqual(inputs.iloc[47].solar_mean_W_m2,48)
  self.assertEqual(rows[0]['solar_mean_W_m2'],25)
  self.assertEqual(str(inputs.iloc[0].timestamp_IST),'2026-12-03 00:00:00')
 def test_missing_solar_is_not_replaced(self):
  data=snapshot();data['response']['hourly']['shortwave_radiation'][30]=None
  with self.assertRaises(weather.WeatherUnavailable):weather.forecast_inputs(data,'2026-12-03',12)
 def test_forecast_depth_assumptions_and_physical_output(self):
  with patch.object(weather,'fetch_forecast',return_value=snapshot()):
   plan=weather.weather_plan(Store(),dict(station_id='test'),persist=False,now=NOW)
  self.assertEqual(plan['date'],'2026-12-03');self.assertEqual(len(plan['schedule']),24)
  self.assertEqual(len(plan['trace']),48);self.assertEqual(len(plan['baseline_summary']),4)
  self.assertEqual(plan['groundwater_reference']['depth_m'],12)
  self.assertIn('2025-03-21',plan['groundwater_reference']['source_timestamp_IST'])
  self.assertFalse(plan['groundwater_reference']['groundwater_forecast'])
  self.assertEqual(plan['initial_state']['daily_delivered_L'],0)
  for row in plan['trace']:
   self.assertEqual(row['depth_m'],12)
   if int(row['timestamp_IST'][11:13])>=18:self.assertEqual(row['water_L'],0)
   self.assertLessEqual(row['hydraulic_W'],row['input_W']*.85*.6+1e-5)
 def test_manual_depth_and_day_three(self):
  with patch.object(weather,'fetch_forecast',return_value=snapshot()):
   plan=weather.weather_plan(Store(),dict(station_id='test',days_ahead=3,groundwater_depth_m=20),persist=False,now=NOW)
  self.assertEqual(plan['date'],'2026-12-05');self.assertEqual(plan['groundwater_reference']['depth_m'],20)
  self.assertIsNone(plan['groundwater_reference']['source_timestamp_IST'])
  self.assertAlmostEqual(plan['config']['intake_depth_m'],30.5)
 def test_request_validation_before_network(self):
  with patch.object(weather,'fetch_forecast') as fetch:
   for fields in [dict(days_ahead=0),dict(days_ahead=True),dict(groundwater_depth_m=-2),dict(groundwater_depth_m=float('nan')),dict(config={'array_Wp':-1}),dict(station_id='unknown')]:
    with self.subTest(fields=fields),self.assertRaises(ValueError):weather.weather_plan(Store(),{'station_id':'test',**fields},persist=False,now=NOW)
   fetch.assert_not_called()
 def test_offline_failure_has_no_fabricated_forecast(self):
  with patch.object(weather,'_cache',{}),patch.object(weather,'urlopen',side_effect=URLError('offline')):
   with self.assertRaisesRegex(weather.WeatherUnavailable,'no synthetic forecast'):weather.fetch_forecast(13,77)
 def test_forecast_saved_separately_and_round_trips(self):
  with tempfile.TemporaryDirectory() as directory,patch.object(service,'DB',Path(directory)/'test.sqlite3'),patch.object(weather,'fetch_forecast',return_value=snapshot()):
   plan=weather.weather_plan(Store(),dict(station_id='test'),now=NOW)
   self.assertEqual(weather.load_weather_plan(plan['id']),plan)
   self.assertEqual(service.history(),[])

if __name__=='__main__':unittest.main(verbosity=2)
