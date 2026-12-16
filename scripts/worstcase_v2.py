#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Tighter worst-case AREA (entry 50). Current A' = max(A_entry35(size), k x rate x 12 h) (entries 35, 42). Candidates replace the
area with multiples of a most-likely n: n_geo = sqrt(n_persist x n_learnedArea) (data/area_learn/blend.json), n_persist, n_learnedArea,
optionally with a size-law floor c2 x A_entry35. Cell order: current (earliest arrival, then distance) or the learned order.
Constants are fitted for pooled capture of observed +12 h growth, on Aug 2-11, checked on Aug 12-14 (development; learnedArea and the
cell scores out of fold). Uncontained fire-days only (the cell_rank feature sets).

  worstcase_v2.py dev                    fit on Aug 2-11, check on Aug 12-14 -> data/worstcase_v2/results_dev.md
  worstcase_v2.py freeze                 refit the chosen rule on Aug 2-14 -> data/worstcase_v2/rule.json (refuses to overwrite)
  worstcase_v2.py test ISSUE...          ONE-TIME: A' vs the frozen rule on issues with cell_rank features (frozen models)
"""
import datetime as dt, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell_rank as C, area_learn as A, persist_size as S

OUT = S.ROOT / 'data/worstcase_v2'; OUT.mkdir(parents=True, exist_ok=True)
DAYS = [f'2026-08-{d:02d}T12:00' for d in range(2, 15)]
WCK = json.loads((S.ROOT / 'data/worstcase_tail/rule.json').read_text())['k']
ALPHA = json.loads((S.ROOT / 'data/persist_size/rule.json').read_text())['alpha']
CAL = json.loads((S.ROOT / 'data/worstcase3/calibration.json').read_text())
ARMS = ['wcp', 'geo', 'persist', 'lA', 'geo+floor']  # families; each in order cur / lrn
C2GRID = [0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0]


def table(fds, scores, lA):
    """per fire-day: meta numbers + cumulative hits under each order."""
    rows = []
    for fd, s, la in zip(fds, scores, lA):
        m = fd['meta']; cap = len(fd['y_dom']) + len(fd['y_rest']); rate = m['rate_cells_h']
        a35 = round(m['A_km2'] / m['cell']); npers = A.persist_n(m, ALPHA)
        cum = {}
        for o, od in (('cur', np.arange(len(fd['y_dom']))), ('lrn', np.argsort(-s, kind='stable'))):
            cum[o] = np.concatenate([[0], np.cumsum(np.concatenate([fd['y_dom'][od], fd['y_rest']]))])
        rows.append(dict(issue=m['issue'], fire=m['fire'], n_obs=m['n_obs'], cap=cap, a35=a35, size=m['size_km2'], n_plain=m['n_plain'],
                         wcp=max(a35, round(WCK * rate * 12)) if rate else a35, persist=npers, lA=la,
                         geo=max(1, round(np.sqrt(npers * la))), cum=cum,
                         exp=CAL['a'] * m['size_km2'] ** CAL['b'] / m['cell']))
    return pd.DataFrame(rows)


def area(d, fam, p):
    if fam == 'wcp':
        return d.wcp.values
    if fam == 'geo+floor':
        return np.maximum(np.round(p[0] * d.geo.values), np.round(p[1] * d.a35.values))
    return np.round(p[0] * d[fam].values)


def evaluate(d, fam, p, order):
    n = np.minimum(np.maximum(area(d, fam, p), 1), d.cap.values).astype(int)
    h = np.array([c[order][k] for c, k in zip(d.cum, n)])
    return n, h


def pooled(d, fam, p, order):
    return evaluate(d, fam, p, order)[1].sum() / d.n_obs.sum()


def solve_c(d, fam, order, target, c2=None):
    lo, hi = 1e-3, 200.0
    f = lambda c: pooled(d, fam, (c, c2) if c2 is not None else (c,), order)
    for _ in range(40):
        mid = np.sqrt(lo * hi)
        lo, hi = (mid, hi) if f(mid) < target else (lo, mid)
    return hi


def fit(d, fam, order, target):
    if fam == 'wcp':
        return ()
    if fam != 'geo+floor':
        return (solve_c(d, fam, order, target),)
    best = None
    for c2 in C2GRID:
        c1 = solve_c(d, fam, order, target, c2); n, _ = evaluate(d, fam, (c1, c2), order)
        if best is None or n.sum() < best[0]:
            best = (n.sum(), (c1, c2))
    return best[1]


def stats(d, fam, p, order):
    n, h = evaluate(d, fam, p, order); big = (d.n_obs >= d.n_obs.quantile(0.9)).values
    sur = ((d.n_obs / d.exp) >= (d.n_obs / d.exp).quantile(0.9)).values; o = d.n_obs.values
    return dict(pooled=h.sum() / o.sum(), mean_fd=(h / o).mean(), ge80=(h / o >= 0.8).mean(), big=h[big].sum() / o[big].sum(),
                surprise=h[sur].sum() / o[sur].sum(), area_pooled=n.sum() / o.sum(), area_median=np.median(n / o))


def boot_diff(d, a, b, B=4000, seed=0):
    """paired bootstrap by fire-day of (a - b): pooled capture, mean capture, pooled area ratio."""
    (na, ha), (nb, hb) = a, b; o = d.n_obs.values; rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(d), (B, len(d)))
    f = lambda x, y: (x[ix].sum(1) / y[ix].sum(1))
    res = {}
    for lab, v, w in (('pooled capture', ha - hb, o), ('area ratio', na - nb, o)):
        s = f(v.astype(float), w.astype(float)); res[lab] = (v.sum() / w.sum(), *np.percentile(s, [2.5, 97.5]))
    v = ha / o - hb / o; m = v[ix].mean(1); res['mean capture'] = (v.mean(), *np.percentile(m, [2.5, 97.5]))
    return res


def build_oof():
    fds = []
    for i in DAYS:
        fds += C.load_all([i])
    scores, fold = A.oof_cell(fds)
    kind = json.loads((S.ROOT / 'data/area_learn/cv_summary.json').read_text())['kind']
    F = np.array([A.area_feats(fd, p) for fd, p in zip(fds, scores)]); M = [fd['meta'] for fd in fds]
    grp = np.array([fold[m['group']] for m in M]); y = np.array([A.target(m, kind) for m in M]); pr = np.zeros(len(y))
    for k in range(5):
        pr[grp == k] = A.ridge_pred(A.ridge_fit(F[grp != k], y[grp != k]), F[grp == k])
    lA = [A.to_n(p, m, kind, len(fd['y_dom']) + len(fd['y_rest'])) for p, m, fd in zip(pr, M, fds)]
    return table(fds, scores, lA)


CANDS = [('wcp', 'cur'), ('wcp', 'lrn'), ('geo', 'cur'), ('geo', 'lrn'), ('persist', 'cur'), ('lA', 'cur'), ('geo+floor', 'cur'), ('geo+floor', 'lrn')]


def cmd_dev():
    d = build_oof(); d.drop(columns='cum').to_csv(OUT / 'rows_dev.csv', index=False)
    fit_d = d[d.issue < '2026-08-12'].reset_index(drop=True); chk = d[d.issue >= '2026-08-12'].reset_index(drop=True)
    base = stats(fit_d, 'wcp', (), 'cur')['pooled']
    md = [f"# Tighter worst case (entry 50), development: constants fitted on Aug 2-11 (n = {len(fit_d)}), checked on Aug 12-14 (n = {len(chk)}); "
          f"learnedArea and cell scores out of fold. A' (wcp) pooled capture on Aug 2-11 = {base:.3f}.", '',
          "cur = current cell order, lrn = learned order. big = top 10% of fire-days by observed growth, surprise = top 10% by observed growth / size law "
          "(within each set). Area = cells marked / observed growth cells. d = paired bootstrap by fire-day vs A' (cur), 95% CI.", '']
    res = {}
    for target, tl in ((0.80, 'target pooled 0.80'), (base, f"target = A' capture {base:.3f}")):
        md += [f'## Constants fitted for {tl} on Aug 2-11', '']
        T = []
        for fam, order in CANDS:
            p = fit(fit_d, fam, order, target) if fam != 'wcp' else ()
            if fam == 'wcp' and target != 0.80:
                continue
            for lab, x in (('Aug 2-11 (fit)', fit_d), ('Aug 12-14 (check)', chk)):
                s = stats(x, fam, p, order); r = dict(rule=f'{fam} {order}', const=' '.join(f'{c:.3g}' for c in p), set=lab, **s)
                if fam != 'wcp' or order != 'cur':
                    b = boot_diff(x, evaluate(x, fam, p, order), evaluate(x, 'wcp', (), 'cur'))
                    r['d pooled cap'] = '%+.3f [%+.3f, %+.3f]' % b['pooled capture']; r['d area'] = '%+.1f [%+.1f, %+.1f]' % b['area ratio']
                T.append(r); res[(target, fam, order, lab)] = (p, s)
        md += [pd.DataFrame(T).round(3).to_markdown(index=False), '']
    (OUT / 'results_dev.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


def apply_rule(d, rule):
    p = tuple(rule['const']); return evaluate(d, rule['family'], p, rule['order'])


def cmd_freeze(fam, order, target):
    f = OUT / 'rule.json'
    if f.exists():
        sys.exit(f'{f} exists: frozen')
    d = build_oof(); target = stats(d, 'wcp', (), 'cur')['pooled'] if target == 'match' else float(target)  # match = A' pooled capture
    p = fit(d, fam, order, target); s = stats(d, fam, p, order)
    f.write_text(json.dumps(dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), family=fam, order=order,
                                 const=list(p), target_pooled_capture=float(target), a_prime_in_sample=stats(d, 'wcp', (), 'cur'), fit_on='Aug 2-14 fire-days (in-sample)', n=len(d),
                                 in_sample=s, n_geo='sqrt(n_persist x n_learnedArea), data/area_learn/blend.json', floor='A_entry35(size) = round(A_km2/cell) of cell_rank meta',
                                 test='worstcase_v2.py test ISSUE... once on Aug 15-30 (frozen cell model.txt, frozen area model)'), indent=1))
    print(f.read_text())


def cmd_test(issues):
    import lightgbm as lgb
    rule = json.loads((OUT / 'rule.json').read_text()); ar = json.loads((S.ROOT / 'data/area_learn/rule.json').read_text())
    M = json.loads((S.ROOT / 'data/area_learn/model.json').read_text())
    cell = lgb.Booster(model_file=str(S.ROOT / 'data/cell_rank/model.txt'))
    fds = C.load_all(issues); scores = [cell.predict(fd['X']) for fd in fds]
    la = [A.to_n(A.ridge_pred(M, A.area_feats(fd, s)[None])[0], fd['meta'], ar['kind'], len(fd['y_dom']) + len(fd['y_rest'])) for fd, s in zip(fds, scores)]
    d = table(fds, scores, la); tag = '_'.join(sorted({i[:10].replace('-', '') for i in issues}))
    base = evaluate(d, 'wcp', (), 'cur'); new = apply_rule(d, rule)
    T = []
    for lab, (n, h), fam, p, o in (("A' (current)", base, 'wcp', (), 'cur'), (f"frozen rule {rule['family']} {rule['order']}", new, rule['family'], tuple(rule['const']), rule['order'])):
        T.append(dict(rule=lab, **stats(d, fam, p, o)))
    b = boot_diff(d, new, base)
    md = [f'# Worst case A\' vs frozen rule (frozen {rule["frozen"]}), issues {tag}, n = {len(d)} fire-days, scored once', '', pd.DataFrame(T).round(3).to_markdown(index=False), '',
          *[f'- rule - A\' {k}: {v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]' for k, v in b.items()]]
    d.drop(columns='cum').to_csv(OUT / f'rows_{tag}.csv', index=False)
    (OUT / f'results_{tag}.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


if __name__ == '__main__':
    a = sys.argv[1:]
    {'dev': cmd_dev, 'freeze': lambda: cmd_freeze(*a[1:4]), 'test': lambda: cmd_test(a[1:])}[a[0]]()
