#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Best-guess ("most likely") forecast files with the learned cell order (MODELLING_LOG entries 43-44).

Area = the ELMFIRE adj1 12 h reach; cells = cell_rank.learned_mask (frozen model, no truth). Cells adj1 also reaches keep
adj1's arrival time (so the 3/6/12 h bands stay); the others arrive at 12 h. Written through forecast_to_geojson.py (120 m smoothing).
  best_guess_export.py aug2     the 73 Aug 2 fires (model_no_aug2.txt: same recipe, trained on Aug 3-11, so Aug 2 is out of sample): forecasts_bounds/FIRE/2026-08-02T1200-lower.json + index.json
  best_guess_export.py aug14    Aug 14 demo fire 64659: forecasts/64659/2026-08-14T1200.json (run after data/multiday/RUN1214M.DONE)
Worst case: WORSTCASE_W=1.0 WORSTCASE_OUT=data/worstcase3 scripts/worstcase_calibrate.py export (run after aug2: it keeps lower_area_km2).
"""
import os, shutil, subprocess, sys, json
from pathlib import Path
os.environ['WORSTCASE_W'] = '1.0'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, rasterio
import cell_rank as cr
import growth_bounds as gb
from selfcal_adj import load_toa

ROOT = cr.ROOT
TMP = ROOT / 'data/bounds/tmp_bestguess'


def export(fire, base, issue, fid, name, state, snap, dst, bound=None, model=None):
    cr.S.set_issue(issue); cr.wc.ws.ISSUE, cr.wc.ws.DAY, cr.wc.ws.MULTI = cr.S.W.ISSUE, cr.S.W.DAY, cr.S.W.MULTI
    mask, meta, P = cr.learned_mask(fire, base, issue, model)
    t0 = load_toa(Path(base))[0]
    flat = np.full(P['toa'].size, -1.0)
    flat[P['start'].ravel()] = 0.0
    m = mask.ravel()
    flat[m] = np.where((t0.ravel()[m] > 0) & (t0.ravel()[m] <= 12 * 3600), t0.ravel()[m], 12 * 3600.0)
    run = TMP / fire / 'outputs'
    shutil.rmtree(run.parent, ignore_errors=True); run.mkdir(parents=True)
    tif = sorted(Path(base).glob('time_of_arrival_*.tif'))[-1]
    with rasterio.open(tif) as src:
        prof = src.profile
    with rasterio.open(run / tif.name, 'w', **prof) as o:
        o.write(flat.reshape(P['toa'].shape).astype(prof['dtype']), 1)
    shutil.copy(Path(base) / 'run.json', run / 'run.json')
    model = ('ELMFIRE physics + learned cell order: most likely growth, area = the ELMFIRE adj1 12 h reach, cells chosen by a '
             'model trained on past fire-days (scripts/cell_rank.py)')
    out = TMP / 'out' / fire
    shutil.rmtree(out, ignore_errors=True)
    subprocess.run(['uv', 'run', '--script', 'scripts/forecast_to_geojson.py', str(run), str(state), issue, str(fid), name, model, str(out), '3,6,12']
                   + (['--perimeter', str(snap)] if snap else []), check=True, cwd=ROOT, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, env=dict(os.environ, FORECAST_SMOOTH_M='120'))
    doc = json.loads(next((out / str(fid)).glob('*-*T*.json')).read_text())
    area = float(m.sum() * P['cell'])
    if bound:
        doc['bound'] = {'case': 'lower', 'method': 'learned cell order at the adj1 12 h reach area (cell_rank.py)', 'area_km2': area,
                        'cells_selected': int(m.sum()), 'fire_size_km2': P['size_km2'], 'footprint_members': [os.path.relpath(u, ROOT) for u in P['used']]}
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_text(json.dumps(doc, separators=(',', ':'), ensure_ascii=False))
    return area


def aug2():
    idxp = ROOT / gb.OUTDIR / 'index.json'
    idx = json.loads(idxp.read_text())
    import lightgbm as lgb  # Aug 2 is in the frozen model's training days: the demo uses the same recipe trained on Aug 3-11
    model = lgb.Booster(model_file=str(cr.OUT / 'model_no_aug2.txt'))
    for e in idx['forecasts']:
        fire = f"map20260802-{e['fire_id']}"
        e['lower_area_km2'] = export(fire, gb.control_dir(fire), '2026-08-02T12:00', e['fire_id'], e['name'],
                                     gb.fire_file(fire, 'fire-state.tif'), gb.snapshot_place(e['fire_id']),
                                     ROOT / gb.OUTDIR / e['path_lower'], bound=True, model=model)
        cr.log.info('%s lower %.2f km2', fire, e['lower_area_km2'])
    idx['note'] = 'lower = learned cell order at the adj1 12 h reach area (entries 43-44); upper = recent-growth worst case (entries 35, 42)'
    idxp.write_text(json.dumps(idx, indent=1))


def aug14():
    fire, fid = 'map20260814-64659', 64659
    export(fire, ROOT / f'data/perimeter_batch/{fire}/runs/physics3/adj1/outputs', '2026-08-14T12:00', fid, 'Border 2',
           ROOT / f'data/h2h/demo/{fire}-state.tif', None, ROOT / f'earth/public/data/forecasts/{fid}/2026-08-14T1200.json')


if __name__ == '__main__':
    os.chdir(ROOT)
    {'aug2': aug2, 'aug14': aug14}[sys.argv[1]]()
    shutil.rmtree(TMP, ignore_errors=True)
