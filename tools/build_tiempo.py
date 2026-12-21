# Descarga viento/tiempo (MET Norway) y oleaje (NOAA GFS-Wave) y genera app/tiempo.json
import json,math,time,datetime as dt,urllib.request,os,sys,tempfile
import numpy as np
A=os.path.join(os.environ.get('AQ_APP',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app')),'')
EXP=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'exposicion.json')))
os.makedirs(A,exist_ok=True)
UA={'User-Agent':'almeria-quest-map/1.0 (personal hobby map)'}
def get(u,t=40):
  return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read()
now=dt.datetime.now(dt.timezone.utc)
t0=(now.replace(minute=0,second=0,microsecond=0)-dt.timedelta(hours=now.hour%3))
NS=int(os.environ.get('AQ_SLOTS','56'));SL=[t0+dt.timedelta(hours=3*i) for i in range(NS)]
GRID=[(round(la,2),round(lo,2)) for la in np.arange(36.75,37.80,.25) for lo in np.arange(-2.98,-1.60,.27)]
def met(lat,lon):
  j=json.loads(get(f"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat={lat:.4f}&lon={lon:.4f}"))
  ts=j['properties']['timeseries'];T=[dt.datetime.fromisoformat(x['time'].replace('Z','+00:00')) for x in ts]
  out=[]
  for s in SL:
    k=min(range(len(T)),key=lambda i:abs((T[i]-s).total_seconds()))
    if abs((T[k]-s).total_seconds())>3*3600:out.append(None);continue
    d=ts[k]['data'];i=d['instant']['details'];nx=d.get('next_1_hours') or d.get('next_6_hours') or {}
    p=(d.get('next_1_hours') or {}).get('details',{}).get('precipitation_amount')
    if p is None:p=round((d.get('next_6_hours') or {}).get('details',{}).get('precipitation_amount',0)/6,1)
    out.append([round(i['wind_speed']*3.6),round(i['wind_from_direction']),round(i.get('wind_speed_of_gust',i['wind_speed']*1.4)*3.6),round(i['air_temperature']),
      (nx.get('summary') or {}).get('symbol_code',''),round(p*3,1)])
  return out,j['geometry']['coordinates'][2] if len(j['geometry']['coordinates'])>2 else None
# --- oleaje GFS-Wave
def gfswave():
  import xarray as xr
  for back in range(0,30,6):
    c=now-dt.timedelta(hours=back+4);run=c.replace(hour=c.hour//6*6,minute=0,second=0,microsecond=0)
    d=run.strftime('%Y%m%d');hh=run.strftime('%H');res={}
    try:
      for s in SL:
        f=int((s-run).total_seconds()//3600)
        if f<0:f=0
        f=f//3*3 if f<120 else f//6*6
        u=(f"https://nomads.ncep.noaa.gov/cgi-bin/filter_gfswave.pl?dir=%2Fgfs.{d}%2F{hh}%2Fwave%2Fgridded&file=gfswave.t{hh}z.global.0p25.f{f:03d}.grib2"
           "&var_HTSGW=on&var_DIRPW=on&var_PERPW=on&subregion=&toplat=38&leftlon=-3.5&rightlon=-1&bottomlat=36")
        if f in res:continue
        b=get(u,60)
        if len(b)<200:raise Exception('no')
        fn=tempfile.mktemp(suffix='.grb2');open(fn,'wb').write(b)
        ds=xr.open_dataset(fn,engine='cfgrib',backend_kwargs={'indexpath':''})
        res[f]=(ds.latitude.values,ds.longitude.values-360,ds['swh'].values,ds['dirpw'].values,ds['perpw'].values);os.remove(fn);time.sleep(.3)
      return run,res
    except Exception as e:print('gfswave',d,hh,e);continue
  return None,{}
run,WV=gfswave()
def wf(s):
  f=max(0,int((s-run).total_seconds()//3600));return f//3*3 if f<120 else f//6*6
def wavesat(lat,lon,s):
  if not WV:return None
  f=wf(s)
  if f not in WV:return None
  la,lo,h,dr,pe=WV[f];best=None
  for i in range(len(la)):
    for j in range(len(lo)):
      if np.isnan(h[i,j]):continue
      dd=math.hypot((la[i]-lat)*111,(lo[j]-lon)*89)
      if dd<45 and (best is None or dd<best[0]):best=(dd,i,j)
  if not best:return None
  _,i,j=best;return [round(float(h[i,j]),1),round(float(dr[i,j])),round(float(pe[i,j]))]
OUT={'updated':now.strftime('%Y-%m-%dT%H:%MZ'),'t0':t0.strftime('%Y-%m-%dT%H:00Z'),'dt':3,'n':NS,
     'src':['MET Norway (viento, temperatura, lluvia)']+(['NOAA GFS-Wave (oleaje, pasada '+run.strftime('%d/%m %Hz')+')'] if WV else []),'grid':[],'sp':{},'waves':[]}
for la,lo in GRID:
  try:w,al=met(la,lo);OUT['grid'].append([la,lo,w,al])
  except Exception as e:print('grid',la,lo,e)
  time.sleep(.15)
for sid,e in EXP.items():
  try:w,_=met(e['lat'],e['lng'])
  except Exception as ex:print('sp',sid,ex);continue
  OUT['sp'][sid]={'w':w,'o':[wavesat(e['lat'],e['lng'],t) for t in SL],**e};time.sleep(.15)
if WV:
  la,lo,h,_,_=WV[min(WV)]
  for i in range(0,len(la),2):
    for j in range(0,len(lo),2):
      if not np.isnan(h[i,j]):
        OUT['waves'].append([round(float(la[i]),2),round(float(lo[j]),2),[ (lambda f:[round(float(WV[f][2][i,j]),1),round(float(WV[f][3][i,j]))] if f in WV and not np.isnan(WV[f][2][i,j]) else None)(wf(s)) for s in SL]])
if len(OUT['grid'])<10 or len(OUT['sp'])<10:sys.exit('MET Norway no respondió bien: no escribo tiempo.json')
dst=sys.argv[1] if len(sys.argv)>1 else A+'tiempo.json'
json.dump(OUT,open(dst,'w'),separators=(',',':'))
print(dst,os.path.getsize(dst),'bytes; grid',len(OUT['grid']),'spots',len(OUT['sp']),'olas',len(OUT['waves']),OUT['src'])
