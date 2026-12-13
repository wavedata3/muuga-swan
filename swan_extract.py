"""Usage: python swan_extract.py swan_YYYYMMDDHH.nc swan.json
Dependencies: pip install xarray netCDF4 numpy
Publish resulting JSON at SWAN_JSON_URL. Run on each new model file.
"""
import sys, json, re, math, os
from pathlib import Path
from datetime import datetime, timezone
import xarray as xr
import numpy as np
src, out = map(Path, sys.argv[1:])
m = re.fullmatch(r'swan_(\d{10})\.nc', src.name)
if not m: raise ValueError('Expected swan_YYYYMMDDHH.nc')
run = datetime.strptime(m[1], '%Y%m%d%H').replace(tzinfo=timezone.utc)
with xr.open_dataset(src) as ds:
    q = ds.sel(latitude=59.509, longitude=24.9555, method='nearest')
    lat, lon = float(q.latitude), float(q.longitude)
    dist = 111.195 * math.hypot(lat-59.509,(lon-24.9555)*math.cos(math.radians(59.509)))
    if dist > 1: raise ValueError('Grid point exceeds 1 km')
    values = [float(v) if np.isfinite(v) and v>=0 else None for v in q.hs.values]
    if not any(v is not None for v in values): raise ValueError('No valid wave heights')
    data = dict(model_run=run.isoformat(), latitude=lat, longitude=lon, distance_km=dist, hourly=dict(time=[np.datetime_as_string(t,unit='s')+'Z' for t in q.time.values],wave_height=values))
    tmp=out.with_suffix('.tmp'); tmp.write_text(json.dumps(data,allow_nan=False)); os.replace(tmp,out)
