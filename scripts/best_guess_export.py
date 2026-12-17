#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Best-guess ("most likely") forecast files with the learned cell order (MODELLING_LOG entries 43-44).

Area = the ELMFIRE adj1 12 h reach; cells = cell_rank.learned_mask (frozen model, no truth). Cells adj1 also reaches keep
adj1's arrival time (so the 3/6/12 h bands stay); the others arrive at 12 h. Written through forecast_to_geojson.py (120 m smoothing).
Entry 53: area = geo blend sqrt(n_persist x n_learnedArea) (entry 48), cells in the learned order.
  best_guess_export.py aug2     the 73 Aug 2 fires, out of sample: model_no_aug2.txt (Aug 3-11), area_learn/model_no_aug2.json and worstcase_v2/rule_no_aug2.json
                                (scripts/demo_fit_no_aug2.py, Aug 3-14): FIRE/2026-08-02T1200-lower.json, -upper_tight.json (c x geo) + index.json
  best_guess_export.py aug14    Aug 14 demo fire 64659: area model refit on Aug 2-13, daily cell model for Aug 14: forecasts/64659/2026-08-14T1200.json
Wide worst case (A', unchanged): WORSTCASE_W=1.0 WORSTCASE_OUT=data/worstcase3 scripts/worstcase_calibrate.py export (rewrites index.json from the old one: run it BEFORE aug2).
"""
import os, shutil, subprocess, sys, json
from pathlib import Path
os.environ['WORSTCASE_W'] = '1.0'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, rasterio
import cell_rank as cr
import area_learn as A
import growth_bounds as gb
from selfcal_adj import load_toa

ROOT = cr.ROOT
TMP = ROOT / 'data/bounds/tmp_bestguess'
ALPHA = json.loads((ROOT / 'data/persist_size/rule.json').read_text())['alpha']


def sizes(fire, base, issue, model, M, kind, c):
    """order (learned cell order, no truth), meta, grid, and the entry-48 geo n plus the entry-50 tight n = round(c x geo)."""
    meta, X, o, n_dom, P = cr.features(fire, base, issue, truth=False, keep_order=True)
    s = model.predict(X)
    order = np.concatenate([o[:n_dom][np.argsort(-s, kind='stable')], o[n_dom:]])
    la = A.to_n(A.ridge_pred(M, A.area_feats(dict(meta=meta, X=X), s)[None])[0], meta, kind, len(o))
    pe = A.persist_n(meta, ALPHA)
    geo = min(len(o), max(1, round(np.sqrt(pe * la))))
    return order, meta, P, geo, (min(len(o), max(1, round(c * geo))) if c else None)


def write(order, n, P, base, t0, fid, name, state, snap, dst, issue, case, method, text):
    flat = np.full(P['toa'].size, -1.0)
    flat[P['start'].ravel()] = 0.0
    sel = order[:n]
    flat[sel] = np.where((t0.ravel()[sel] > 0) & (t0.ravel()[sel] <= 12 * 3600), t0.ravel()[sel], 12 * 3600.0)
    run = TMP / str(fid) / case / 'outputs'
    shutil.rmtree(run.parent, ignore_errors=True); run.mkdir(parents=True)
    tif = sorted(Path(base).glob('time_of_arrival_*.tif'))[-1]
    with rasterio.open(tif) as src:
        prof = src.profile
    with rasterio.open(run / tif.name, 'w', **prof) as o:
        o.write(flat.reshape(P['toa'].shape).astype(prof['dtype']), 1)
    shutil.copy(Path(base) / 'run.json', run / 'run.json')
    out = TMP / 'out' / str(fid) / case
    shutil.rmtree(out, ignore_errors=True)
    subprocess.run(['uv', 'run', '--script', 'scripts/forecast_to_geojson.py', str(run), str(state), issue, str(fid), name, text, str(out), '3,6,12']
                   + (['--perimeter', str(snap)] if snap else []), check=True, cwd=ROOT, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, env=dict(os.environ, FORECAST_SMOOTH_M='120'))
    doc = json.loads(next((out / str(fid)).glob('*-*T*.json')).read_text())
    area = float(n * P['cell'])
    if method:
        doc['bound'] = {'case': case, 'method': method, 'area_km2': area, 'cells_selected': int(n), 'fire_size_km2': P['size_km2'],
                        'footprint_members': [os.path.relpath(u, ROOT) for u in P['used']]}
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_text(json.dumps(doc, separators=(',', ':'), ensure_ascii=False))
    return area


def export(fire, base, issue, fid, name, state, snap, dst, model, M, kind, c=None, tight_dst=None):
    cr.S.set_issue(issue); cr.wc.ws.ISSUE, cr.wc.ws.DAY, cr.wc.ws.MULTI = cr.S.W.ISSUE, cr.S.W.DAY, cr.S.W.MULTI
    order, meta, P, geo, tight = sizes(fire, base, issue, model, M, kind, c)
    t0 = load_toa(Path(base))[0]
    bound = dst is not None and bool(tight_dst)  # Aug 14 has no bounds block
    a = write(order, geo, P, base, t0, fid, name, state, snap, dst, issue, 'lower',
              'learned cell order at the geo-blend area sqrt(n_persist x n_learnedArea) (entries 48, 52)' if bound else None,
              'ELMFIRE physics + learned cell order: most likely growth, area = geometric mean of a recent-growth-rate size and a learned size, '
              'cells chosen by a model trained on past fire-days (scripts/cell_rank.py, area_learn.py)')
    at = None
    if tight_dst:
        at = write(order, tight, P, base, t0, fid, name, state, snap, tight_dst, issue, 'upper_tight',
                   f'learned cell order at {c:.2f} x the geo-blend area (worstcase_v2.py, entry 50)',
                   'ELMFIRE physics + learned cell order: tighter worst case, area = c x the most-likely area, sized to hold the same pooled capture of past growth')
    return a, at, geo, tight


def aug2():
    import lightgbm as lgb  # Aug 2 is in the frozen models' training days: the demo refits on Aug 3-14 (entry 53, demo_fit_no_aug2.py)
    model = lgb.Booster(model_file=str(cr.OUT / 'model_no_aug2.txt'))
    M = json.loads((ROOT / 'data/area_learn/model_no_aug2.json').read_text())
    kind = json.loads((ROOT / 'data/area_learn/rule.json').read_text())['kind']
    c = json.loads((ROOT / 'data/worstcase_v2/rule_no_aug2.json').read_text())['const'][0]
    idxp = ROOT / gb.OUTDIR / 'index.json'
    idx = json.loads(idxp.read_text())
    for e in idx['forecasts']:
        fire = f"map20260802-{e['fire_id']}"
        e['path_upper_tight'] = e['path_upper'].replace('-upper', '-upper_tight')
        a, at, geo, tight = export(fire, gb.control_dir(fire), '2026-08-02T12:00', e['fire_id'], e['name'],
                                   gb.fire_file(fire, 'fire-state.tif'), gb.snapshot_place(e['fire_id']),
                                   ROOT / gb.OUTDIR / e['path_lower'], model, M, kind, c, ROOT / gb.OUTDIR / e['path_upper_tight'])
        e['lower_area_km2'], e['upper_tight_area_km2'], e['n_geo'], e['n_tight'] = a, at, geo, tight
        cr.log.info('%s lower %.2f km2 (n %d), tight %.2f km2 (n %d), wide %.2f', fire, a, geo, at, tight, e['upper_area_km2'])
    idx['note'] = ('lower = learned cell order at the geo-blend area (entries 48, 52, 53); upper = wide worst case, recent-growth A\' (entries 35, 42); '
                   'upper_tight = tight worst case, c x geo-blend area in the learned order (entry 50, 53)')
    idxp.write_text(json.dumps(idx, indent=1))


def aug14():
    import lightgbm as lgb  # area model refit on days < Aug 14; cell order = the daily model for Aug 14 (trained on days < Aug 14, entry 49)
    fire, fid = 'map20260814-64659', 64659
    model = lgb.Booster(model_file=str(cr.OUT / 'daily/model_20260814.txt'))
    M = json.loads((ROOT / 'data/area_learn/model_before_aug14.json').read_text())  # same recipe on Aug 2-13 (demo_fit_no_aug2.py)
    kind = json.loads((ROOT / 'data/area_learn/rule.json').read_text())['kind']
    a = export(fire, ROOT / f'data/perimeter_batch/{fire}/runs/physics3/adj1/outputs', '2026-08-14T12:00', fid, 'Border 2',
               ROOT / f'data/h2h/demo/{fire}-state.tif', None, ROOT / f'earth/public/data/forecasts/{fid}/2026-08-14T1200.json', model, M, kind)
    cr.log.info('%s lower %.2f km2 (n %d)', fire, a[0], a[2])


if __name__ == '__main__':
    os.chdir(ROOT)
    {'aug2': aug2, 'aug14': aug14}[sys.argv[1]]()
    shutil.rmtree(TMP, ignore_errors=True)
