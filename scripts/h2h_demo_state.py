#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "shapely>=2.1", "pyproj", "scipy", "pygrib"]
# ///
"""State raster for exporting a head-to-head fire's adj1 run to the ops page: the FEDS perimeter at issue (the start
h2h_score.py / where_skill.prepare used) on the run's 37.5 m grid, arrival 0 s since reference = ISSUE, else nodata.
The h2h collect did not bring back fire-state.tif from Hyak; this stands in for it in forecast_to_geojson.py.
Usage: h2h_demo_state.py ISSUE FIRE OUT.tif   e.g. 2026-08-14T12:00 map20260814-64659 data/h2h/demo/map20260814-64659-state.tif"""
import os, sys
os.environ['WHERE_ISSUE'] = sys.argv[1]
sys.path.insert(0, 'scripts')
import numpy as np, rasterio
import where_skill as W

issue, fire, out = sys.argv[1:4]
toa, valid, transform, crs, res, _ = W.load_toa(W.run_dir(fire)[0])
start, _ = W.truth_start(fire, toa.shape, transform, crs)
state = np.where(start, 0, -1).astype(np.float32)
with rasterio.open(out, 'w', driver='GTiff', height=state.shape[0], width=state.shape[1], count=1, dtype='float32',
                   crs=crs, transform=transform, nodata=-1) as dst:
    dst.write(state, 1)
    dst.update_tags(reference=issue[:16] + 'Z', units='s since reference')
print(fire, 'start cells', int(start.sum()))
