#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "rasterio", "shapely>=2.1", "pyproj", "pygrib", "matplotlib"]
# ///
"""Persistence sizing: how much from the fire's own recent FEDS growth, where from ELMFIRE's arrival order.

Rule (frozen in data/persist_size/rule.json before any test day is scored):
  rate = burnable cells in P_k - P_j / hours between them, P_k the latest FEDS perimeter at or before issue and P_j the
  latest at least 18 h before P_k (fire-observed.json, the perimeters where_skill.truth_start uses), so the window spans a
  whole day and night (a 12 h window before a 12Z issue is mostly night); N = alpha * rate * 12 h cells.
  Predicted growth = the N first cells of burnable & ~start ordered by ELMFIRE arrival (reached in 12 h first), then
  distance to start. Nothing is sized or limited from the truth (unlike where_skill's equal-area domain).
  No P_j -> fallback to the control (toa in (0, 12 h]), counted.
Arms: control (ELMFIRE as run), persist (alpha), oracle (N = observed growth, the ceiling for this ordering).
alpha picked on Aug 2 (where_skill primary + dev, in-sample) from ALPHAS by pooled growth IoU; test days scored once.

Usage: persist_size.py select            Aug 2 grid -> rule.json (refuses to overwrite)
       persist_size.py test               Aug 3-5 + h2h Aug 12-14 with the frozen alpha -> results.{json,md}
"""
import datetime as dt, json, logging, os, sys
from pathlib import Path
import numpy as np

os.environ.setdefault('WHERE_ISSUE', '2026-08-02T12:00')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import where_skill as W
from elmfire_perimeters import utc

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/persist_size'
OUT.mkdir(parents=True, exist_ok=True)
ALPHAS = [0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0]
H = 12
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'persist_size.log')], force=True)
log = logging.getLogger('persist')


def set_issue(issue):
    W.ISSUE, W.DAY, W.MULTI = issue, issue[:10].replace('-', ''), issue != '2026-08-02T12:00'


def fires_for(issue):
    """(fire, outputs dir) pairs: where_skill's frozen manifest for Aug 2-5, the scored h2h fires for Aug 12-14."""
    d = issue[:10].replace('-', '')
    if '2026-08-12' <= issue[:10] <= '2026-08-14':  # h2h days; Aug 3-11 and 15-30 use where_skill manifests
        r = json.loads((ROOT / f'data/h2h/results_{d}.json').read_text())
        return [(f['fire'], ROOT / f'data/perimeter_batch/{f["fire"]}/runs/physics3/adj1/outputs')
                for f in r['fires'] if f['status'] == 'ok']
    m = json.loads((ROOT / ('data/where_skill/manifest.json' if d == '20260802' else f'data/where_skill/{d}/manifest.json')).read_text())
    return [(f['fire'], ROOT / f['run']) for f in m['primary'] + m.get('dev', [])]


def one(fire, outputs):
    P = W.prepare(fire, outputs)
    if P is None:
        return None
    toa, valid, start = P['toa'], P['valid'], P['start']
    import rasterio
    with rasterio.open(W.landscape_path(fire)) as src:
        burnable = src.read(4) > 100
        transform, crs = src.transform, src.crs
    base = burnable & ~start
    obs = P['truth'] & base
    reach = valid & (toa > 0) & (toa <= H * 3600)
    # order: reached cells by arrival, then everything else by distance to start
    key = np.where(reach, toa, H * 3600 + P['dist'])[base]
    order = np.argsort(key, kind='stable')
    obs_b = obs[base]
    cum_hits = np.concatenate([[0], np.cumsum(obs_b[order])])
    rate = rate_cells_h(fire, toa.shape, transform, crs, burnable)
    return dict(fire=fire, n_obs=int(obs.sum()), n_base=int(base.sum()), control_pred=int((reach & base).sum()),
                control_hits=int((reach & obs).sum()), rate_cells_h=rate, cum_hits=cum_hits, n_order=len(order))


def rate_cells_h(fire, shape, transform, crs, burnable):
    """burnable cells/h between the latest FEDS perimeter at or before issue and the latest >= 18 h before it, else None."""
    r = recent_perims(fire, shape, transform, crs)
    return None if r is None else float((r[1] & ~r[0] & burnable).sum()) / r[2]


def recent_perims(fire, shape, transform, crs):
    """(a0, a1, hours): rasters of the latest FEDS perimeter >= 18 h before P_k and of P_k (latest at or before issue), else None."""
    issue, obs_path, _ = W.fire_inputs(fire)
    if fire == 'map20260802-66510':
        obs_path = ROOT / 'data/perimeter_batch/map20260802-66510/associated-observed.json'
    per = sorted(((utc(p['time']), p['geometry']) for p in json.loads(Path(obs_path).read_text())['perimeters']), key=lambda x: x[0])
    pre = [p for p in per if p[0] <= utc(issue)]
    earlier = [p for p in pre if p[0] <= pre[-1][0] - dt.timedelta(hours=18)] if pre else []
    if not earlier:
        return None
    (t0, g0), (t1, g1) = earlier[-1], pre[-1]
    a0 = W.raster_of(g0, shape, transform, crs); a1 = W.raster_of(g1, shape, transform, crs)
    return a0, a1, (t1 - t0).total_seconds() / 3600


def at(r, n):
    n = int(round(min(max(n, 0), r['n_order'])))
    return n, int(r['cum_hits'][n])


def arms(r, alpha):
    out = {'control': (r['control_pred'], r['control_hits']), 'oracle': at(r, r['n_obs'])}
    out['persist'] = out['control'] if r['rate_cells_h'] is None else at(r, alpha * r['rate_cells_h'] * H)
    return out


def scores(rows, alpha):
    tot = {}
    for r in rows:
        for k, (pred, hits) in arms(r, alpha).items():
            t = tot.setdefault(k, dict(pred=0, hits=0, obs=0, iou=[], recall=[], ratio=[]))
            t['pred'] += pred; t['hits'] += hits; t['obs'] += r['n_obs']
            union = pred + r['n_obs'] - hits
            t['iou'].append(hits / union if union else 0.0)
            t['recall'].append(hits / r['n_obs'] if r['n_obs'] else 0.0)
            t['ratio'].append(pred / r['n_obs'] if r['n_obs'] else np.nan)
    res = {}
    for k, t in tot.items():
        res[k] = dict(pooled_iou=t['hits'] / (t['pred'] + t['obs'] - t['hits']), pooled_recall=t['hits'] / t['obs'],
                      pooled_precision=t['hits'] / t['pred'] if t['pred'] else 0.0, pooled_ratio=t['pred'] / t['obs'],
                      mean_iou=float(np.mean(t['iou'])), median_ratio=float(np.nanmedian(t['ratio'])), iou=t['iou'])
    return res


def collect(issues):
    rows = []
    for issue in issues:
        set_issue(issue)
        for fire, outputs in fires_for(issue):
            if not (outputs / 'run.json').exists():
                log.info('%s no run', fire); continue
            try:
                r = one(fire, outputs)
            except Exception as e:
                log.warning('%s failed: %r', fire, e); continue
            if r and r['n_obs'] > 0:
                r['issue'] = issue; rows.append(r)
        log.info('%s: %d fires', issue, sum(r['issue'] == issue for r in rows))
    return rows


def boot(a, b, B=10000, seed=0):
    d = np.asarray(a) - np.asarray(b); rng = np.random.default_rng(seed)
    m = d[rng.integers(0, len(d), (B, len(d)))].mean(1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), int((d > 0).sum()), int((d < 0).sum())


def cmd_select():
    rule = OUT / 'rule.json'
    if rule.exists():
        sys.exit(f'{rule} exists: the rule is frozen')
    rows = collect(['2026-08-02T12:00'])
    grid = {a: scores(rows, a)['persist']['pooled_iou'] for a in ALPHAS}
    best = max(ALPHAS, key=lambda a: grid[a])
    fallback = sum(r['rate_cells_h'] is None for r in rows)
    rule.write_text(json.dumps(dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), alpha=best,
                                    selected_on='2026-08-02T12:00 where_skill primary+dev (in-sample)', n=len(rows),
                                    fallback_fires=fallback, grid_pooled_iou=grid, horizon_h=H, doc=__doc__), indent=1))
    log.info('alpha grid %s -> %s (n=%d, fallback %d)', grid, best, len(rows), fallback)


def cmd_test():
    rule = json.loads((OUT / 'rule.json').read_text())
    a = rule['alpha']
    groups = {'Aug 3-5 (multi-day)': ['2026-08-03T12:00', '2026-08-04T12:00', '2026-08-05T12:00'],
              'Aug 12-14 (PyreCast h2h)': ['2026-08-12T12:00', '2026-08-13T12:00', '2026-08-14T12:00']}
    md = [f'# Persistence sizing, alpha = {a} (frozen {rule["frozen"]}, picked on Aug 2 in-sample)\n',
          'Growth on burnable cells vs FEDS +12 h. pooled = sums over fires; IoU mean = per fire. Diff = persist - control, 95% fire-day bootstrap.\n']
    out = {'rule': rule, 'groups': {}}
    for g, issues in groups.items():
        rows = collect(issues)
        s = scores(rows, a)
        fb = sum(r['rate_cells_h'] is None for r in rows)
        md += [f'\n## {g}: n = {len(rows)} fire-days ({fb} fallback to control)\n',
               '| arm | pooled IoU | pooled recall | pooled precision | area ratio pooled | area ratio median | mean IoU |', '|---|---|---|---|---|---|---|']
        for k in ['control', 'persist', 'oracle']:
            x = s[k]
            md.append(f"| {k} | {x['pooled_iou']:.3f} | {x['pooled_recall']:.3f} | {x['pooled_precision']:.3f} | "
                      f"{x['pooled_ratio']:.2f} | {x['median_ratio']:.2f} | {x['mean_iou']:.3f} |")
        d = boot(s['persist']['iou'], s['control']['iou'])
        md.append(f'\nMean IoU persist - control: {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}], better on {d[3]}, worse on {d[4]}')
        out['groups'][g] = dict(n=len(rows), fallback=fb, scores={k: {kk: vv for kk, vv in v.items() if kk != 'iou'} for k, v in s.items()},
                                diff_mean_iou=d, fires=[{k: v for k, v in r.items() if k != 'cum_hits'} for r in rows])
    (OUT / 'results.md').write_text('\n'.join(md) + '\n')
    (OUT / 'results.json').write_text(json.dumps(out, indent=1))
    print('\n'.join(md))


if __name__ == '__main__':
    {'select': cmd_select, 'test': cmd_test}[sys.argv[1]]()
