#!/usr/bin/env python3
"""Descarga lluvia y temperatura de un spot de setas y escribe app/meteo/<id>.json.
Histórico: Open-Meteo (si responde) o NASA POWER. Previsión: Open-Meteo o MET Norway.
Uso: python3 build_meteo.py <id> <lat> <lon> <altitud_m>"""
import json, sys, datetime as dt, urllib.request, collections, os
sid, lat, lon, elev = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
UA = {"User-Agent": "almeria-quest/1.0 (personal map app)"}
def get(url, t=90):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r: return json.load(r)
today = dt.date.today(); start = today - dt.timedelta(days=420)
days, fc, src = {}, {}, []
try:  # Open-Meteo: modelo a la altitud del punto
    q = f"latitude={lat}&longitude={lon}&elevation={elev:.0f}&daily=precipitation_sum,temperature_2m_min,temperature_2m_max&timezone=Europe%2FMadrid"
    a = get(f"https://archive-api.open-meteo.com/v1/archive?{q}&start_date={start}&end_date={today - dt.timedelta(days=2)}")["daily"]
    for d, p, lo, hi in zip(a["time"], a["precipitation_sum"], a["temperature_2m_min"], a["temperature_2m_max"]):
        if p is not None: days[d] = [round(p, 1), lo, hi, None]
    f = get(f"https://api.open-meteo.com/v1/forecast?{q}&past_days=7&forecast_days=8")["daily"]
    for d, p, lo, hi in zip(f["time"], f["precipitation_sum"], f["temperature_2m_min"], f["temperature_2m_max"]):
        if p is None: continue
        (days if d < str(today) else fc)[d] = [round(p, 1), lo, hi] + ([None] if d < str(today) else [])
    src.append("Open-Meteo")
except Exception as e:
    print("open-meteo no disponible:", e, file=sys.stderr)
if not days:  # NASA POWER (rejilla ~50 km, corrijo temperatura por altitud)
    j = get(f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters=PRECTOTCORR,T2M_MAX,T2M_MIN,GWETTOP&community=AG&longitude={lon}&latitude={lat}&start={start:%Y%m%d}&end={today:%Y%m%d}&format=JSON", 120)
    P = j["properties"]["parameter"]; dz = (elev - j["geometry"]["coordinates"][2]) * -0.0065
    for k, p in P["PRECTOTCORR"].items():
        if p < 0: continue
        d = f"{k[:4]}-{k[4:6]}-{k[6:]}"; s = P["GWETTOP"][k]
        days[d] = [round(p, 1), round(P["T2M_MIN"][k] + dz, 1), round(P["T2M_MAX"][k] + dz, 1), None if s < 0 else round(s, 2)]
    src.append("NASA POWER")
if not fc:  # MET Norway: previsión horaria -> diaria
    j = get(f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat:.4f}&lon={lon:.4f}&altitude={elev:.0f}")
    agg = collections.defaultdict(lambda: [0.0, 99, -99])
    for t in j["properties"]["timeseries"]:
        d = (dt.datetime.fromisoformat(t["time"].replace("Z", "+00:00")) + dt.timedelta(hours=1)).date()
        if d < today: continue
        x = t["data"]; T = x["instant"]["details"]["air_temperature"]; a = agg[str(d)]
        a[1] = min(a[1], T); a[2] = max(a[2], T)
        n1 = x.get("next_1_hours"); n6 = x.get("next_6_hours")
        if n1: a[0] += n1["details"].get("precipitation_amount", 0)
        elif n6 and t["time"][11:13] in ("00", "06", "12", "18"): a[0] += n6["details"].get("precipitation_amount", 0)
    fc = {d: [round(v[0], 1), round(v[1], 1), round(v[2], 1)] for d, v in sorted(agg.items())}
    src.append("MET Norway")
out = {"id": sid, "lat": lat, "lon": lon, "elev": elev, "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "src": src,
       "days": [[d] + v for d, v in sorted(days.items())], "fc": [[d] + v for d, v in sorted(fc.items())]}
p = os.path.join(os.environ.get("AQ_APP", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app")), "meteo", sid + ".json")
os.makedirs(os.path.dirname(p), exist_ok=True)
json.dump(out, open(p, "w"), separators=(",", ":"))
print(p, len(out["days"]), "días,", len(out["fc"]), "de previsión,", "+".join(src))
