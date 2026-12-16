#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Learned growth AREA: how many cells to take from the learned cell order (cell_rank.py) for the next 12 h.

Per fire-day, truth-free features available at issue: log size, log recent rate (+ has_rate flag), log n_plain (adj1 reach),
log cells any member reaches, log mean member reach (sum of frac_reach), log n_dom, log hot cells within 1 km, share of the domain
within 1 km of hot cells, median distance to recent growth, log expected area (sum of the cell model's probabilities over the
domain). Model: ridge (alpha 1, standardised, NaN -> train mean) on TARGET = log(n_obs+1) ('abs') or its ratio to n_plain ('ratio'),
chosen up front by out-of-fold RMSE on the log target. N = clip(exp(pred) - 1, 1, n_cand).

Everything is out of fold: cell scores AND area model use cell_rank's fold scheme (5 folds grouped by fire id, permutation seed 0).

  area_learn.py cv             OOF on Aug 2-11 (+ Aug 12-14 if features exist) -> data/area_learn/results_cv.md
  area_learn.py freeze         refuses to overwrite; model.json + rule.json (trained on all development days)
  area_learn.py test ISSUE...  frozen area model + frozen cell model (data/cell_rank/model.txt) on issues whose features exist
"""
import datetime as dt, json, logging, os, sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell_rank as C
import persist_size as S

OUT = S.ROOT / 'data/area_learn'; OUT.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'area_learn.log')], force=True)
log = logging.getLogger('area_learn')

SETS = {'Aug 2-11': C.DEV + C.TEST, 'Aug 12-14': [f'2026-08-{d}T12:00' for d in (12, 13, 14)]}
FN = ['log_size', 'log_rate', 'has_rate', 'log_nplain', 'log_nreach', 'log_meanreach', 'log_ndom', 'log_hot1', 'share_hot1',
      'grow_med', 'log_exp']
RIDGE = 1.0
TARGET = None  # chosen in cv, recorded in rule.json
col = {n: i for i, n in enumerate(C.FEATS)}


def area_feats(fd, p):
    """p: cell-model probabilities over the domain (OOF in cv, frozen model in test)."""
    m, X = fd['meta'], fd['X']; hot, grow = X[:, col['hot_dist_km']], X[:, col['grow_dist_km']]
    near = np.nan_to_num(hot, nan=1e9) <= 1.0
    has = m['rate_cells_h'] is not None
    gm = np.nanmedian(grow) if np.isfinite(grow).any() else np.nan
    return np.array([np.log(m['size_km2'] + 1e-3), np.log(m['rate_cells_h'] * m['cell'] + 1e-4) if has else np.nan, float(has),
                     np.log(m['n_plain'] + 1), np.log((X[:, col['frac_reach']] > 0).sum() + 1),
                     np.log(X[:, col['frac_reach']].sum() + 1), np.log(m['n_dom'] + 1), np.log(near.sum() + 1), near.mean(),
                     gm, np.log(p.sum() + 1)])


def target(m, kind):
    y = np.log(m['n_obs'] + 1)
    return y - np.log(m['n_plain'] + 1) if kind == 'ratio' else y


def ridge_fit(F, y):
    mu = np.nanmean(F, 0); mu = np.where(np.isfinite(mu), mu, 0.0)
    Z = np.where(np.isfinite(F), F, mu); sd = Z.std(0); sd[sd == 0] = 1
    Z = (Z - mu) / sd; ym = y.mean()
    w = np.linalg.solve(Z.T @ Z + RIDGE * np.eye(Z.shape[1]), Z.T @ (y - ym))
    return dict(mu=mu.tolist(), sd=sd.tolist(), w=w.tolist(), b=float(ym))


def ridge_pred(M, F):
    Z = (np.where(np.isfinite(F), F, np.array(M['mu'])) - np.array(M['mu'])) / np.array(M['sd'])
    return Z @ np.array(M['w']) + M['b']


def to_n(pred, m, kind, n_cap):
    lg = pred + (np.log(m['n_plain'] + 1) if kind == 'ratio' else 0.0)
    return int(np.clip(round(np.exp(lg) - 1), 1, n_cap))


def folds_for(fds):
    groups = sorted({fd['meta']['group'] for fd in fds})
    return {g: i % 5 for i, g in enumerate(np.random.default_rng(0).permutation(groups))}


def oof_cell(fds, cols=None):
    fold = folds_for(fds); scores = [None] * len(fds); ix = [C.FEATS.index(c) for c in (cols or C.FEATS)]
    for k in range(5):
        model = C.train([fd for fd in fds if fold[fd['meta']['group']] != k], cols)
        for i, fd in enumerate(fds):
            if fold[fd['meta']['group']] == k:
                scores[i] = model.predict(fd['X'][:, ix])
    return scores, fold


def oof_area(fds, scores, fold, kind):
    """out-of-fold learnedArea n per fire-day (ridge on area_feats, same folds as the cell scores)."""
    F = np.array([area_feats(fd, p) for fd, p in zip(fds, scores)]); M = [fd['meta'] for fd in fds]
    grp = np.array([fold[m['group']] for m in M]); y = np.array([target(m, kind) for m in M]); pr = np.zeros(len(y))
    for k in range(5):
        pr[grp == k] = ridge_pred(ridge_fit(F[grp != k], y[grp != k]), F[grp == k])
    return [to_n(p, m, kind, len(fd['y_dom']) + len(fd['y_rest'])) for p, m, fd in zip(pr, M, fds)]


def arms(fds, scores, ns):
    """ns: dict arm -> list of n per fire-day. Order = learned scores. Returns rows."""
    rows = []
    for i, (fd, s) in enumerate(zip(fds, scores)):
        m = fd['meta']; od = np.argsort(-s, kind='stable'); cap = len(od) + len(fd['y_rest'])
        r = dict(issue=m['issue'], fire=m['fire'], n_obs=m['n_obs'])
        for a, v in ns.items():
            n = int(min(v[i], cap)); h = C.hits_at(fd, od, n)
            r[f'{a}_n'] = n; r[f'{a}_hits'] = h; r[f'{a}_iou'] = h / (n + m['n_obs'] - h) if n + m['n_obs'] - h else 0.0
        rows.append(r)
    return pd.DataFrame(rows)


def persist_n(m, alpha):
    return m['n_plain'] if m['rate_cells_h'] is None else max(1, round(alpha * m['rate_cells_h'] * C.H))


def report(d, title, out, extra=()):
    names = [a for a in ['plainA', 'learnedArea', 'persist', 'geo', 'oracle'] if f'{a}_iou' in d]
    t = pd.DataFrame({a: dict(mean_IoU=d[f'{a}_iou'].mean(),
                              pooled_IoU=d[f'{a}_hits'].sum() / (d[f'{a}_n'].sum() + d.n_obs.sum() - d[f'{a}_hits'].sum()),
                              area_ratio_pooled=d[f'{a}_n'].sum() / d.n_obs.sum(),
                              area_ratio_median=(d[f'{a}_n'] / d.n_obs).median()) for a in names}).T
    md = [title, '', 'All arms use the learned cell order; n = cells taken. plainA n = adj1 12 h reach; persist = entry-39 alpha x '
          'recent rate x 12 h (fallback n_plain); oracle n = observed growth. Area ratio = n / observed growth.', '', t.round(3).to_markdown(), '']
    pairs = [('learnedArea', 'plainA'), ('persist', 'plainA'), ('learnedArea', 'persist')] + ([('geo', 'plainA'), ('geo', 'persist')] if 'geo' in names else [])
    for a, b in pairs:
        r = S.boot(d[f'{a}_iou'], d[f'{b}_iou'])
        md.append(f'- mean IoU {a} - {b}: {r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}], better {r[3]}, worse {r[4]} (n = {len(d)})')
    md += list(extra)
    (OUT / out).write_text('\n'.join(md) + '\n'); print('\n'.join(md))


def selfcheck(fds):
    """cell_rank cv scheme on Aug 2-7 only must reproduce rows_cv.csv lrn_plainA_hits."""
    dev = [fd for fd in fds if fd['meta']['issue'] in {i[:10] for i in C.DEV}]
    sc, _ = oof_cell(dev)
    d = arms(dev, sc, {'plainA': [fd['meta']['n_plain'] for fd in dev]})
    ref = pd.read_csv(S.ROOT / 'data/cell_rank/rows_cv.csv')
    j = d.merge(ref, on=['issue', 'fire']); assert len(j) == len(dev) == len(ref)
    assert (j.plainA_hits == j.lrn_plainA_hits).all(), 'plainA arm differs from cell_rank rows_cv.csv'
    log.info('selfcheck: plainA hits match rows_cv.csv on %d Aug 2-7 fire-days', len(j))


def cmd_cv():
    alpha = json.loads((S.ROOT / 'data/persist_size/rule.json').read_text())['alpha']
    fds = []
    for issues in SETS.values():
        fds += C.load_all(issues)
    selfcheck(fds)
    scores, fold = oof_cell(fds)
    F = np.array([area_feats(fd, p) for fd, p in zip(fds, scores)])
    grp = np.array([fold[fd['meta']['group']] for fd in fds]); M = [fd['meta'] for fd in fds]
    oof = {}; rmse = {}
    for kind in ('abs', 'ratio'):
        y = np.array([target(m, kind) for m in M]); pr = np.zeros(len(y))
        for k in range(5):
            pr[grp == k] = ridge_pred(ridge_fit(F[grp != k], y[grp != k]), F[grp == k])
        off = np.array([np.log(m['n_plain'] + 1) for m in M]) if kind == 'ratio' else 0
        oof[kind] = pr; rmse[kind] = float(np.sqrt(np.mean((pr + off - np.log([m['n_obs'] + 1 for m in M])) ** 2)))
    kind = min(rmse, key=rmse.get); log.info('OOF log-RMSE %s -> target %s', rmse, kind)
    caps = [len(fd['y_dom']) + len(fd['y_rest']) for fd in fds]
    ns = dict(plainA=[m['n_plain'] for m in M], learnedArea=[to_n(p, m, kind, c) for p, m, c in zip(oof[kind], M, caps)],
              persist=[persist_n(m, alpha) for m in M], oracle=[m['n_obs'] for m in M])
    d = arms(fds, scores, ns)
    d['set'] = ['Aug 12-14' if m['issue'] >= '2026-08-12' else 'Aug 2-11' for m in M]
    d.to_csv(OUT / 'rows_cv.csv', index=False)
    md = [f'# Learned area, out of fold (cell scores and area model, 5 folds by fire id; in-sample days, OOF only)', '',
          f'Area-model log-RMSE OOF: {rmse}; target chosen: {kind}. Configurations tried: 2 (abs, ratio), ridge alpha {RIDGE} fixed.', '']
    open(OUT / 'results_cv.md', 'w').close()
    for name in SETS:
        s = d[d.set == name]
        if len(s):
            report(s, f'## {name} (n = {len(s)} fire-days)', 'tmp.md')
            md += (OUT / 'tmp.md').read_text().splitlines() + ['']
    (OUT / 'tmp.md').unlink()
    (OUT / 'results_cv.md').write_text('\n'.join(md) + '\n')
    s = d[d.set == 'Aug 2-11']; b = S.boot(s.learnedArea_iou, s.plainA_iou)
    json.dump(dict(kind=kind, rmse=rmse, diff_aug2_11=b[:3]), open(OUT / 'cv_summary.json', 'w'))
    log.info('learnedArea - plainA mean IoU Aug 2-11: %+.3f [%+.3f, %+.3f]', *b[:3])


def cmd_freeze():
    rule = OUT / 'rule.json'
    if rule.exists():
        sys.exit(f'{rule} exists: the rule is frozen')
    summ = json.loads((OUT / 'cv_summary.json').read_text()); kind = summ['kind']
    fds = []
    for issues in SETS.values():
        fds += C.load_all(issues)
    scores, _ = oof_cell(fds)  # training feature log_exp uses OOF probabilities, as in cv
    F = np.array([area_feats(fd, p) for fd, p in zip(fds, scores)])
    M = ridge_fit(F, np.array([target(fd['meta'], kind) for fd in fds]))
    (OUT / 'model.json').write_text(json.dumps(M))
    rule.write_text(json.dumps(dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), kind=kind, feats=FN,
                                    ridge=RIDGE, cell_model='data/cell_rank/model.txt', persist_rule='data/persist_size/rule.json',
                                    trained_on='Aug 2-14 12Z fire-days (cell OOF probabilities for log_exp)', n=len(fds),
                                    cv=summ, test_needs='features for the issues (cell_rank.py features), frozen cell model, this model.json',
                                    doc=__doc__), indent=1))
    print(rule.read_text())


def cmd_test(issues):
    import lightgbm as lgb
    cell = lgb.Booster(model_file=str(S.ROOT / 'data/cell_rank/model.txt'))
    rule = json.loads((OUT / 'rule.json').read_text()); M = json.loads((OUT / 'model.json').read_text()); kind = rule['kind']
    alpha = json.loads((S.ROOT / 'data/persist_size/rule.json').read_text())['alpha']
    fds = C.load_all(issues); scores = [cell.predict(fd['X']) for fd in fds]
    caps = [len(fd['y_dom']) + len(fd['y_rest']) for fd in fds]; mm = [fd['meta'] for fd in fds]
    pr = [ridge_pred(M, area_feats(fd, s)[None])[0] for fd, s in zip(fds, scores)]
    la, pe = [to_n(p, m, kind, c) for p, m, c in zip(pr, mm, caps)], [persist_n(m, alpha) for m in mm]
    geo = [max(1, round((a * b) ** 0.5)) for a, b in zip(la, pe)]  # frozen blend, data/area_learn/blend.json (entry 48)
    d = arms(fds, scores, dict(plainA=[m['n_plain'] for m in mm], learnedArea=la, persist=pe, geo=geo, oracle=[m['n_obs'] for m in mm]))
    tag = '_'.join(sorted({i[:10].replace('-', '') for i in issues}))
    d.to_csv(OUT / f'rows_{tag}.csv', index=False)
    report(d, f'# Learned area, frozen {rule["frozen"]}, issues {tag}, n = {len(d)} fire-days', f'results_{tag}.md')


if __name__ == '__main__':
    a = sys.argv[1:]
    {'cv': cmd_cv, 'freeze': cmd_freeze, 'test': lambda: cmd_test(a[1:])}[a[0]]()
