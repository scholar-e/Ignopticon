#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "rasterio", "shapely>=2.1", "pyproj", "pygrib"]
# ///
"""Persistence picks the ensemble member: how much from the fire's recent FEDS growth (persist_size.py's target), the
physics member whose 12 h reach is closest to it (|log| ratio, burnable cells outside the start) supplies where.

Members: the 11 worst-case members of data/multiday (adj1 + wind dir/speed + dead moisture), data/perimeter_batch/FIRE/
runs/physics3/M/outputs. Modes: 'pick' = the chosen member's 12 h reach as is; 'pick_cut' = the chosen member's arrival
order cut/extended (then distance) to the target, as persist_size. Target N = alpha * rate * 12 h; no rate -> adj1 reach.
Mode and alpha chosen on Aug 2 (multiday set, in-sample) by pooled growth IoU -> data/persist_member/rule.json (frozen);
Aug 3-5 scored once. Aug 12-14 has adj1 only, so it cannot be tested there.

Usage: persist_member.py select | test
"""
import datetime as dt, json, logging, os, sys
from pathlib import Path
import numpy as np
import rasterio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import persist_size as S
W = S.W
from selfcal_adj import load_toa

ROOT = S.ROOT
OUT = ROOT / 'data/persist_member'
OUT.mkdir(parents=True, exist_ok=True)
H = S.H
log = logging.getLogger('persist_member')
logging.getLogger().addHandler(logging.FileHandler(OUT / 'persist_member.log'))


def members(fire):
    from multiday import _members  # the frozen 11 (Aug 2 folders also hold older adj0.5 / adj1-wind0.7 runs: left out)
    names = {'adj1', *_members()}
    d = ROOT / f'data/perimeter_batch/{fire}/runs/physics3'
    return sorted(m for m in names if (d / m / 'outputs/run.json').exists())


def one(fire):
    """adj1-based start/truth (persist_size.one) plus each member's reach and arrival-order hit curve."""
    adj1 = ROOT / f'data/perimeter_batch/{fire}/runs/physics3/adj1/outputs'
    r = S.one(fire, adj1)
    if r is None or r['n_obs'] == 0:
        return None
    P = W.prepare(fire, adj1)
    with rasterio.open(W.landscape_path(fire)) as src:
        burnable = src.read(4) > 100
    base = burnable & ~P['start']; obs = P['truth'] & base; obs_b = obs[base]
    r['members'] = {}
    for m in members(fire):
        toa, valid, *_ = load_toa(ROOT / f'data/perimeter_batch/{fire}/runs/physics3/{m}/outputs')
        if toa.shape != base.shape:
            continue
        reach = valid & (toa > 0) & (toa <= H * 3600)
        order = np.argsort(np.where(reach, toa, H * 3600 + P['dist'])[base], kind='stable')
        r['members'][m] = dict(pred=int((reach & base).sum()), hits=int((reach & obs).sum()),
                               cum_hits=np.concatenate([[0], np.cumsum(obs_b[order])]))
    return r


def predict(r, alpha, mode):
    """(pred, hits) for one fire."""
    if r['rate_cells_h'] is None or 'adj1' not in r['members']:
        return r['control_pred'], r['control_hits']
    target = alpha * r['rate_cells_h'] * H
    m = min(r['members'], key=lambda k: abs(np.log((r['members'][k]['pred'] + 1) / (target + 1))))
    x = r['members'][m]
    if mode == 'pick':
        return x['pred'], x['hits']
    n = int(round(min(max(target, 0), len(x['cum_hits']) - 1)))
    return n, int(x['cum_hits'][n])


def score(rows, f):
    pred = hits = obs = 0; ious = []
    for r in rows:
        p, h = f(r); pred += p; hits += h; obs += r['n_obs']
        ious.append(h / (p + r['n_obs'] - h) if p + r['n_obs'] - h else 0.0)
    return dict(pooled_iou=hits / (pred + obs - hits), pooled_recall=hits / obs, pooled_precision=hits / pred if pred else 0.0,
                pooled_ratio=pred / obs, mean_iou=float(np.mean(ious)), iou=ious)


def collect(issue):
    S.set_issue(issue); W.MULTI = True  # Aug 2 too: the multiday runs in data/perimeter_batch, where the members are
    man = json.loads((ROOT / 'data/multiday/manifest.json').read_text())['issues'][issue]['fires']
    rows = []
    for f in man:
        if f.get('containment', 'uncontained') != 'uncontained':
            continue
        try:
            r = one(f['fire'])
        except Exception as e:
            log.warning('%s: %r', f['fire'], e); continue
        if r:
            r['issue'] = issue; rows.append(r)
    log.info('%s: %d fires, members per fire %s', issue, len(rows), sorted({len(r['members']) for r in rows}))
    return rows


def cmd_select():
    rule = OUT / 'rule.json'
    if rule.exists():
        sys.exit(f'{rule} exists: the rule is frozen')
    rows = collect('2026-08-02T12:00')
    grid = {f'{mode} {a}': score(rows, lambda r: predict(r, a, mode))['pooled_iou'] for mode in ['pick', 'pick_cut'] for a in S.ALPHAS}
    best = max(grid, key=grid.get)
    ctl = score(rows, lambda r: (r['control_pred'], r['control_hits']))['pooled_iou']
    rule.write_text(json.dumps(dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), mode=best.split()[0],
                                    alpha=float(best.split()[1]), selected_on='2026-08-02T12:00 multiday uncontained (in-sample)',
                                    n=len(rows), control_pooled_iou=ctl, grid_pooled_iou=grid, doc=__doc__), indent=1))
    log.info('control %.3f; grid %s -> %s', ctl, {k: round(v, 3) for k, v in grid.items()}, best)


def cmd_test():
    rule = json.loads((OUT / 'rule.json').read_text()); a, mode = rule['alpha'], rule['mode']
    pa = json.loads((ROOT / 'data/persist_size/rule.json').read_text())['alpha']
    rows = [r for i in ['2026-08-03T12:00', '2026-08-04T12:00', '2026-08-05T12:00'] for r in collect(i)]
    arms = {'control (adj1)': lambda r: (r['control_pred'], r['control_hits']),
            f'persist_size (alpha {pa}, entry 39)': lambda r: (r['control_pred'], r['control_hits']) if r['rate_cells_h'] is None
            else S.at(r, pa * r['rate_cells_h'] * H),
            f'persist_member ({mode}, alpha {a})': lambda r: predict(r, a, mode),
            'oracle area (adj1 order)': lambda r: S.at(r, r['n_obs'])}
    s = {k: score(rows, f) for k, f in arms.items()}
    md = [f'# Persistence picks the member, frozen {rule["frozen"]} ({mode}, alpha {a}; picked on Aug 2, in-sample)\n',
          f'Aug 3-5, uncontained multiday fire-days with observed burnable growth: n = {len(rows)} '
          f'({sum(r["rate_cells_h"] is None for r in rows)} without a rate -> adj1).\n',
          '| arm | pooled IoU | pooled recall | pooled precision | area ratio pooled | mean IoU |', '|---|---|---|---|---|---|']
    md += [f"| {k} | {x['pooled_iou']:.3f} | {x['pooled_recall']:.3f} | {x['pooled_precision']:.3f} | {x['pooled_ratio']:.2f} | {x['mean_iou']:.3f} |"
           for k, x in s.items()]
    keys = list(arms)
    for other in keys[:2]:
        d = S.boot(s[keys[2]]['iou'], s[other]['iou'])
        md.append(f'\nMean IoU persist_member - {other}: {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}], better on {d[3]}, worse on {d[4]}')
    picks = {}
    for r in rows:
        if r['rate_cells_h'] is not None and 'adj1' in r['members']:
            t = a * r['rate_cells_h'] * H
            m = min(r['members'], key=lambda k: abs(np.log((r['members'][k]['pred'] + 1) / (t + 1))))
            picks[m] = picks.get(m, 0) + 1
    md.append(f'\nMembers picked: {dict(sorted(picks.items(), key=lambda x: -x[1]))}')
    (OUT / 'results.md').write_text('\n'.join(md) + '\n')
    (OUT / 'results.json').write_text(json.dumps({'rule': rule, 'n': len(rows), 'picks': picks,
                                                  'scores': {k: {kk: vv for kk, vv in v.items() if kk != 'iou'} for k, v in s.items()}}, indent=1))
    print('\n'.join(md))


if __name__ == '__main__':
    {'select': cmd_select, 'test': cmd_test}[sys.argv[1]]()
