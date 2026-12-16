#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Entry 51 (development, Aug 2-14 only): can the 11-member ELMFIRE ensemble be replaced by the adj1 control alone?
The ensemble sets (i) the cell_rank domain (max(2 A_entry35, any-member reach)), (ii) the worst-case cell order (earliest arrival
over members, then distance) and (iii) toa_min_h / frac_reach. Here every one of those uses adj1 only (the first run dir):
domain = max(2 A_entry35, adj1 reach), order = adj1 arrival then distance, cell model without toa_min_h and frac_reach.

  ensemble_ablation.py features ISSUE...   adj1-only features -> data/screen/ensemble/feat/DAY/FIRE.npz (same fire-days as cell_rank/feat)
  ensemble_ablation.py run                 5-fold OOF by fire (as cell_rank cv / screen.py), most-likely + worst case -> results.md
"""
import json, logging, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell_rank as C, area_learn as A, persist_size as S, worstcase_v2 as V
import worstcase_calibrate as wc

OUT = S.ROOT / 'data/screen/ensemble'; ADJ = OUT / 'feat'; ADJ.mkdir(parents=True, exist_ok=True)
DAYS = [f'2026-08-{d:02d}T12:00' for d in range(2, 15)]
DROP = ('toa_min_h', 'frac_reach')
COLS = [c for c in C.FEATS if c not in DROP]
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'ensemble.log')], force=True)
log = logging.getLogger('ensemble')


def cmd_features(issues):
    orig = wc.hit_dirs
    wc.hit_dirs = lambda fire, base: orig(fire, base)[:1]  # adj1 control only: wc.load and cell_rank.features see one member
    for issue in issues:
        S.set_issue(issue); wc.ws.ISSUE, wc.ws.DAY, wc.ws.MULTI = S.W.ISSUE, S.W.DAY, S.W.MULTI
        day = issue[:10].replace('-', ''); d = ADJ / day; d.mkdir(exist_ok=True)
        for fire, base in S.fires_for(issue):
            if not (C.FEAT / day / f'{fire}.npz').exists() or (d / f'{fire}.npz').exists():
                continue  # only the fire-days of the ensemble feature set
            meta, X, yd, yr = C.features(fire, base, issue)
            n0 = json.loads(str(np.load(C.FEAT / day / f'{fire}.npz')['meta']))['n_obs']
            if n0 != meta['n_obs']:  # ensemble members' extra t=0 cells enlarge the start set
                log.warning('n_obs differs %s: ensemble %d adj1 %d', fire, n0, meta['n_obs'])
            np.savez_compressed(d / f'{fire}.npz', X=X, y_dom=yd, y_rest=np.packbits(yr), n_rest=len(yr), meta=json.dumps(meta))
            log.info('%s %s members %d dom %d obs %d', day, fire, meta['members'], meta['n_dom'], meta['n_obs'])


def load_adj1():
    old, C.FEAT = C.FEAT, ADJ
    try:
        return C.load_all(DAYS)
    finally:
        C.FEAT = old


def boot_idx(n, B=4000, seed=0):
    return np.random.default_rng(seed).integers(0, n, (B, n))


def ci(v, ix, w=None):
    """point and 95% CI of mean(v) (w None) or sum(v)/sum(w), paired bootstrap by fire-day (ix shared across arms)."""
    f = (lambda x: x.mean(1)) if w is None else None
    s = v[ix].mean(1) if w is None else v[ix].sum(1) / w[ix].sum(1)
    p = v.mean() if w is None else v.sum() / w.sum()
    return f'{p:+.3f} [{np.percentile(s, 2.5):+.3f}, {np.percentile(s, 97.5):+.3f}]'


def most_likely(fF, fA, ix, md):
    alpha = json.loads((S.ROOT / 'data/persist_size/rule.json').read_text())['alpha']
    kind = json.loads((S.ROOT / 'data/area_learn/cv_summary.json').read_text())['kind']
    sF, fold = A.oof_cell(fF); sA, foldA = A.oof_cell(fA, COLS); assert fold == foldA
    lF, lA = A.oof_area(fF, sF, fold, kind), A.oof_area(fA, sA, fold, kind)
    res = {}
    for name, fds, sc, la in (('ensemble', fF, sF, lF), ('adj1 only', fA, sA, lA)):
        M = [fd['meta'] for fd in fds]; pn = [A.persist_n(m, alpha) for m in M]
        geo = [max(1, round(np.sqrt(a * b))) for a, b in zip(pn, la)]
        res[name] = (A.arms(fds, sc, dict(plainA=[m['n_plain'] for m in M], geo=geo)), M)
    dF, dA = res['ensemble'][0], res['adj1 only'][0]
    ref = pd.read_csv(S.ROOT / 'data/screen/rows_t1.csv').merge(dF, on=['issue', 'fire'])
    log.info('selfcheck vs screen rows_t1: %d rows, plainA hits differ %d, geo_n differ %d', len(ref),
             (ref.plainA_hits_x != ref.plainA_hits_y).sum(), (ref.geo_n_x != ref.geo_n_y).sum())
    nobs = dF.n_obs.values.astype(float)
    mA, mF = res['adj1 only'][1], res['ensemble'][1]
    md += ['## Part 1: most-likely forecast (5-fold OOF by fire, learned order, Aug 2-14, development)', '',
           f'n = {len(dF)} fire-days. Mean domain cells: ensemble {np.mean([m["n_dom"] for m in mF]):.0f}, adj1 {np.mean([m["n_dom"] for m in mA]):.0f}; '
           f'fire-days with observed growth outside the domain: ensemble {sum(m["n_obs"] > fd["y_dom"].sum() for m, fd in zip(mF, fF))}, '
           f'adj1 {sum(m["n_obs"] > fd["y_dom"].sum() for m, fd in zip(mA, fA))}. Self-check vs screen rows_t1.csv (nondeterminism): '
           f'plainA hits differ on {(ref.plainA_hits_x != ref.plainA_hits_y).sum()} of {len(ref)}.', '']
    t = {}
    for a in ('plainA', 'geo'):
        for nm, d in (('ensemble', dF), ('adj1 only', dA)):
            h = d[f'{a}_hits'].values; n = d[f'{a}_n'].values
            t[f'{a} {nm}'] = dict(mean_IoU=d[f'{a}_iou'].mean(), pooled_IoU=h.sum() / (n.sum() + nobs.sum() - h.sum()), area_ratio_pooled=n.sum() / nobs.sum())
    md += [pd.DataFrame(t).T.round(3).to_markdown(), '']
    for a in ('plainA', 'geo'):
        d = dA[f'{a}_iou'].values - dF[f'{a}_iou'].values
        pool = lambda d_, ix_: d_[f'{a}_hits'].values[ix_].sum() / (d_[f'{a}_n'].values[ix_].sum() + nobs[ix_].sum() - d_[f'{a}_hits'].values[ix_].sum())
        pb = np.array([pool(dA, i) - pool(dF, i) for i in ix]); pp = pool(dA, slice(None)) - pool(dF, slice(None))
        md.append(f'- {a}, adj1 only - ensemble: mean IoU {ci(d, ix)} (better {(d > 0).sum()}, worse {(d < 0).sum()}); pooled IoU {pp:+.3f} [{np.percentile(pb, 2.5):+.3f}, {np.percentile(pb, 97.5):+.3f}]')
    dF.to_csv(OUT / 'rows_ml_ensemble.csv', index=False); dA.to_csv(OUT / 'rows_ml_adj1.csv', index=False)
    return sF, sA, lF, lA


def worst_case(fF, fA, sF, sA, lF, lA, ix, md):
    rule = json.loads((S.ROOT / 'data/worstcase_v2/rule.json').read_text()); c = tuple(rule['const'])
    tF = V.table(fF, sF, lF)                      # current order and learned order, ensemble pipeline
    tA = V.table(fA, sA, lF)                      # adj1 orders at the same n (n_geo from the current pipeline)
    tA2 = V.table(fA, sA, lA)                     # adj1 orders with adj1's own n_geo (secondary)
    log.info('fire-days whose candidate count or observed growth differs between pipelines: %d', int(((tF.cap != tA.cap) | (tF.n_obs != tA.n_obs)).sum()))
    assert (tF.cap == tA.cap).mean() > 0.99
    o = tF.n_obs.values.astype(float); big = (tF.n_obs >= tF.n_obs.quantile(0.9)).values
    sur = ((tF.n_obs / tF.exp) >= (tF.n_obs / tF.exp).quantile(0.9)).values
    arms = {'ensemble cur': (tF, 'cur'), 'ensemble lrn': (tF, 'lrn'), 'adj1 cur': (tA, 'cur'), 'adj1 lrn': (tA, 'lrn')}
    md += ['', '## Part 2: worst case at the same area (Aug 2-14, development; orders out of fold)', '',
           f'n = {len(tF)} fire-days; big = top 10% by observed growth ({big.sum()}), surprise = top 10% by growth / size law ({sur.sum()}). '
           "cur = earliest arrival then distance (ensemble: over members; adj1: control only); lrn = learned order (adj1 lrn: cell model without the two ensemble features, adj1 domain). "
           'Area rows are identical across orders (same n).', '']
    for fam, p, base, lab in (('wcp', (), 'ensemble cur', "A' (current worst case; baseline ensemble cur)"),
                              ('geo', c, 'ensemble lrn', f'entry-50 rule n = {c[0]} x n_geo (baseline ensemble lrn)')):
        n0, h0 = V.evaluate(tF, fam, p, 'cur' if fam == 'wcp' else 'lrn')
        T = []; H = {}
        for nm, (d, od) in arms.items():
            n, h = V.evaluate(d, fam, p, od); H[nm] = h
            s = V.stats(d, fam, p, od); T.append(dict(order=nm, **{k: s[k] for k in ('pooled', 'mean_fd', 'ge80', 'big', 'surprise', 'area_pooled')}))
        md += [f'### {lab}', '', pd.DataFrame(T).round(3).to_markdown(index=False), '']
        for nm in arms:
            if nm == base:
                continue
            h, hb = H[nm], H[base]
            ms = lambda m: ci(h / o - hb / o if m is None else None, ix) if m is None else ''
            md.append(f'- {nm} - {base}: pooled capture {ci(h - hb, ix, o)}; mean per fire-day {ci(h / o - hb / o, ix)}; '
                      f'big {ci((h - hb) * big, ix, o * big)}; surprise {ci((h - hb) * sur, ix, o * sur)}')
        md.append('')
    n1, h1 = V.evaluate(tA2, 'geo', c, 'lrn'); n2, h2 = V.evaluate(tF, 'geo', c, 'lrn')
    md.append(f'Secondary, adj1 lrn with its own n_geo (c = {c[0]}): pooled capture {h1.sum() / o.sum():.3f} at area {n1.sum() / o.sum():.1f}x '
              f'(ensemble lrn {h2.sum() / o.sum():.3f} at {n2.sum() / o.sum():.1f}x); pooled capture diff {ci(h1 - h2, ix, o)}, area diff {ci(n1 - n2, ix, o)}.')
    tF.drop(columns='cum').to_csv(OUT / 'rows_wc.csv', index=False)


def cmd_run():
    fF, fA = C.load_all(DAYS), load_adj1()
    assert [(f['meta']['issue'], f['meta']['fire']) for f in fF] == [(f['meta']['issue'], f['meta']['fire']) for f in fA], 'fire-day sets differ'
    log.info('%d fire-days', len(fF)); ix = boot_idx(len(fF))
    md = ['# Entry 51: adj1 control only vs the 11-member ensemble (development, Aug 2-14, uncontained fire-days; paired bootstrap 95% by fire-day)', '']
    sF, sA, lF, lA = most_likely(fF, fA, ix, md)
    worst_case(fF, fA, sF, sA, lF, lA, ix, md)
    (OUT / 'results.md').write_text('\n'.join(md) + '\n'); log.info('\n' + '\n'.join(md))


if __name__ == '__main__':
    a = sys.argv[1:]
    {'features': lambda: cmd_features(a[1:]), 'run': cmd_run}[a[0]]()
