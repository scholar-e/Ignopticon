#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "matplotlib", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Pool already-scored per-issue results_learned_DAY.json (same rows h2h_score.py --learned wrote) into results_pooled_learned_*.
Used when a single multi-issue h2h_score run cannot finish (learned-grid assert from cross-issue state). Usage: h2h_pool.py ISSUE..."""
import json, sys
sys.argv = [sys.argv[0], sys.argv[1]] + sys.argv[1:]
import h2h_score as S
S.ARMS.append('learned'); S.PRE = 'results_learned_'
issues = sys.argv[2:]; rows, counts = [], {}
for i in issues:
    d = i[:10].replace('-', ''); r = json.load(open(S.H / f'results_learned_{d}.json'))
    rows += r['fires']; counts[i] = r['manifest_counts']
S.report(' + '.join(issues), counts, rows, S.PRE.replace('results_', 'results_pooled_') + '_'.join(i[:10].replace('-', '') for i in issues))
