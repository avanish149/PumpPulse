"""Data alignment, provenance and gap-safety checks for all imported regions."""
import unittest
import numpy as np
import pandas as pd
from data import DataStore
from dataset_store import supported_segments
from service import simulate, state_at
from recommendations import recommend
from robustness import challenge

class MultiRegionTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.store=DataStore()
 def test_source_inventory_and_quarantine(self):
  d={r['id']:r for r in self.store.datasets}
  self.assertEqual(set(d),{'bengaluru','hisar','chandigarh','delhi'})
  self.assertEqual(sum(r['stations'] for r in d.values()),178)
  self.assertEqual(d['hisar']['quarantined_rows'],133697)
  self.assertEqual(d['hisar']['stations'],17)
  self.assertEqual(d['chandigarh']['duplicate_rows'],1)
  self.assertTrue(any(s['region']=='delhi' and not s['coordinates_valid'] for s in self.store.stations))
  self.assertTrue(any(s['region']=='delhi' and not s['replay_available'] for s in self.store.stations))
 def test_regional_solar_and_signed_depth(self):
  for region in ['hisar','chandigarh','delhi']:
   s=next(s for s in self.store.stations if s['region']==region and s['replay_available'])
   day=s['coverage_ranges'][0]['start'];inputs,meta=self.store.prepare(s['id'],day,day)
   self.assertEqual(len(inputs),48);self.assertEqual(meta['station']['region'],region)
   self.assertEqual(len(meta['sources']),2)
   self.assertIn('UTC timestamps shifted +05:30',meta['solar_time_alignment'])
   value=self.store.solars[region].loc[pd.Timestamp(day+' 05:30')]
   self.assertEqual(inputs.iloc[12].solar_mean_W_m2,value)
   self.assertEqual(inputs.iloc[11].solar_mean_W_m2,value)
   anchors=inputs[inputs.groundwater_raw_level_m.notna()]
   if region in ('hisar','delhi'):
    self.assertGreater(len(anchors),0)
    np.testing.assert_allclose(anchors.groundwater_depth_m_assumed,anchors.groundwater_raw_level_m.abs())
   else:self.assertTrue(inputs.groundwater_provenance.str.contains('Seasonal interpolation').any())
   self.assertTrue((inputs.groundwater_depth_m_assumed>0).all())
 def test_missing_and_invalid_observations_break_segments(self):
  g=pd.DataFrame({'time':pd.to_datetime(['2025-01-01 00:00','2025-01-01 06:00','2025-01-01 12:00','2025-01-01 18:00','2025-01-02 06:00','2025-01-02 12:00']),
                  'Ground Water Level':[3,4,np.nan,5,6,7]})
  self.assertEqual(supported_segments(g,6),[(g.time.iloc[0],g.time.iloc[1]),(g.time.iloc[4],g.time.iloc[5])])
  for s in self.store.stations:
   if not s['replay_available']:
    with self.assertRaises(ValueError):self.store.prepare(s['id'],s['start'],s['start'])
  s=next(s for s in self.store.stations if s['region']=='hisar' and len(s['coverage_ranges'])>1)
  gap=(pd.Timestamp(s['coverage_ranges'][0]['end'])+pd.Timedelta(days=1)).strftime('%Y-%m-%d')
  with self.assertRaisesRegex(ValueError,'coverage'):self.store.prepare(s['id'],gap,gap)
 def test_each_region_runs_policies_timeline_planner_and_uncertainty(self):
  for region in ['hisar','chandigarh','delhi']:
   s=next(s for s in self.store.stations if s['region']==region and s['replay_available']);day=s['coverage_ranges'][0]['start']
   with self.subTest(region=region):
    exp=simulate(self.store,dict(station_id=s['id'],start=day,end=day),save=False)
    self.assertEqual(len(exp['half_hourly']),192)
    state=state_at(exp,day+'T19:00','P3')
    self.assertEqual(state['state']['depth_m'],state['input']['groundwater_depth_m_assumed']);self.assertEqual(state['status'],'OFF')
    self.assertEqual(len(recommend(exp,dict(date=day),persist=False)['trace']),48)
    trial=challenge(exp,dict(date=day,scenarios=10,seed=42),persist=False)
    self.assertEqual(sum(x['wins'] for x in trial['summary'])+trial['no_feasible_scenarios'],10)

if __name__=='__main__':unittest.main(verbosity=2)
