# ELMFIRE perimeter forecasts

`index.json` lists the available forecasts. Each GeoJSON contains cumulative
burned-area Polygon/MultiPolygon features at issue (+0), +6, +12 and +24 hours.
Coordinates are WGS84 longitude/latitude. Draw polygon outlines to show the
predicted perimeter; disconnected hotspots remain separate components.

First case: Widemouth 2, issued August 2, 2026 at 12:00 UTC, simulated on a
37.5 m landscape grid using LANDFIRE fuels and HRRR forecast weather.
The initial footprint uses hotspots and the latest FEDS outline available
at issue. Recent hot cells initialize active burning. Cumulative area includes
previously burned ground, so it differs from ELMFIRE's actively simulated area.

The spread multiplier is 0.02 with live herbaceous moisture 90%, carried over
from the earlier Widemouth case study. No new tuning was done for this export.
This is one deterministic experimental forecast, not a confidence envelope.
Grid spacing is not positional accuracy; VIIRS observations and inferred
FEDS outlines are coarser. Polygons are not convex hulls or smoothed buffers.

Reproduce from the repository root:

```
uv run scripts/elmfire_perimeters.py \
  data/elmfire/widemouth/perimeter-0802/adj0.02/outputs \
  earth/public/data/perimeters/66510/2026-08-02T1200.geojson
```

The ops map's existing growth bands are exported separately under
`data/forecasts/` using the same observation-time initial footprint.
