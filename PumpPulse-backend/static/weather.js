(()=>{
 const get=id=>document.getElementById(id),escape=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),number=(v,d=0)=>v===null||v===undefined?'—':Number(v).toLocaleString('en-IN',{maximumFractionDigits:d});
 let generation=0,pending=false,forecast=null;
 function changed(){generation++;if(forecast)get('weatherStatus').textContent='Settings changed. The displayed forecast plan still uses its saved station, date and configuration. Generate again to update it.';}
 get('form').addEventListener('input',changed);get('station_id').addEventListener('change',changed);
 get('weatherDays').addEventListener('change',changed);get('weatherDepth').addEventListener('input',changed);
 function clear(){get('weatherSummary').replaceChildren();get('weatherTable').replaceChildren();get('weatherExports').replaceChildren();get('weatherAssumptions').replaceChildren();forecast=null;}
 get('fetchWeather').addEventListener('click',async()=>{
  if(pending)return;pending=true;const revision=generation;get('fetchWeather').disabled=true;
  get('weatherStatus').textContent='Fetching the weather forecast and comparing pump-policy rollouts…';clear();
  try{
   const setup=settings(),value=get('weatherDepth').value;
   const request={station_id:setup.station_id,config:setup.config,days_ahead:Number(get('weatherDays').value)};
   if(value!=='')request.groundwater_depth_m=Number(value);
   const response=await fetch('/api/weather-plans',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)}),data=await response.json();
   if(!response.ok)throw Error(data.error||'Forecast request failed');
   if(revision!==generation){get('weatherStatus').textContent='Settings changed during the request. Generate again for the current settings.';return;}
   forecast=data;
   const ref=data.groundwater_reference,summary=data.summary;
   get('weatherStatus').textContent='Forecast plan saved for '+data.date+' IST · '+data.station.name+' · fetched '+new Date(data.forecast_fetched_at).toLocaleString();
   get('weatherSummary').innerHTML='<div class="unc-context"><strong>Groundwater scenario: '+number(ref.depth_m,3)+' m below ground</strong><p>'+escape(ref.mode)+(ref.source_timestamp_IST?' · historical reference '+escape(ref.source_timestamp_IST)+' IST':'')+'. This is not a live water-level reading.</p></div><div class="metric-grid">'+[['Planned delivery',number(summary.water_L)+' L'],['Daily target',number(data.config.daily_target_L)+' L'],['Forecast-plan energy',number(summary.energy_kWh,2)+' kWh'],['Modelled stress',number(summary.wear_u,2)+' u'],['Demand shortfall',number(summary.shortfall_L)+' L'],['Low-water-risk hours',number(summary.low_water_risk_hours,1)]].map(([label,value])=>'<div class="metric"><span>'+escape(label)+'</span><strong>'+escape(value)+'</strong></div>').join('')+'</div><p>'+escape(summary.full_target_met?'The forecast scenario meets the daily demand.':'The forecast scenario does not meet the daily demand under these settings.')+'</p>';
   const windows=[];for(const row of data.schedule){const previous=windows.at(-1);if(previous&&previous.policy===row.recommended_policy)previous.end=Number(row.hour_IST.slice(0,2))+1;else windows.push({start:row.hour_IST,end:Number(row.hour_IST.slice(0,2))+1,policy:row.recommended_policy});}
   get('weatherSummary').innerHTML+='<h3>Forecast policy windows</h3><div class="metric-grid">'+windows.map(w=>'<div class="metric"><span>'+w.start+'–'+String(w.end).padStart(2,'0')+':00 IST</span><strong>'+escape(w.policy)+'</strong></div>').join('')+'</div><p class="small">End times are exclusive. Scroll the table to inspect all 24 hours.</p>';
   const headings=['Hour IST','Forecast solar W/m²','Temperature °C','Cloud %','Rain chance %','Policy / action','Speed :00 / :30','Planned water L','Planned kWh','Reason'];
   get('weatherTable').innerHTML='<thead><tr>'+headings.map(h=>'<th>'+escape(h)+'</th>').join('')+'</tr></thead><tbody>'+data.schedule.map(r=>'<tr>'+[r.hour_IST,number(r.solar_mean_W_m2,1),number(r.temperature_2m,1),number(r.cloud_cover),number(r.precipitation_probability),r.recommended_policy,number(r.speed_first_half_pct)+'% / '+number(r.speed_second_half_pct)+'%',number(r.expected_water_L),number(r.expected_energy_kWh,3),r.reason].map(v=>'<td>'+escape(v)+'</td>').join('')+'</tr>').join('')+'</tbody>';
   get('weatherExports').innerHTML='<a class="button secondary" href="/api/weather-plans/'+data.id+'/schedule.csv">Forecast schedule CSV</a> <a class="button secondary" href="/api/weather-plans/'+data.id+'" download="forecast-'+data.date+'.json">Full forecast plan JSON</a>';
   get('weatherAssumptions').innerHTML='<p>Weather forecasts by <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo</a>. <a href="https://open-meteo.com/en/docs" target="_blank" rel="noopener">Provider documentation</a>. Requested station: '+number(data.station.latitude,5)+'°N, '+number(data.station.longitude,5)+'°E. Provider grid: '+number(data.provider_grid.latitude,5)+'°N, '+number(data.provider_grid.longitude,5)+'°E.</p>'+data.assumptions.map(a=>'<p>'+escape(a)+'</p>').join('');
  }catch(error){clear();get('weatherStatus').textContent=error.message;}
  finally{pending=false;get('fetchWeather').disabled=false;}
 });
 (async()=>{try{await window.modelCatalogueReady;get('fetchWeather').disabled=false;}catch(e){get('weatherStatus').textContent=e.message;}})();
})();
