#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Screening tests (entry 48) on development days Aug 2-14 only; all results development / out-of-fold. Writes data/screen/.
  screen.py t1 | t2 | t3 | t4"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell_rank as C, area_learn as A, persist_size as S
import lightgbm as lgb
OUT = S.ROOT / 'data/screen'; OUT.mkdir(exist_ok=True)
DAYS = [f'2026-08-{d:02d}T12:00' for d in range(2, 15)]
FIX = lambda n: n  # (kept trivial)


def ci(a, b):
    r = S.boot(a, b); return f'{r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}] (better {r[3]}, worse {r[4]})'


def pooled(d, a):
    h = d[f'{a}_hits'].sum(); return h / (d[f'{a}_n'].sum() + d.n_obs.sum() - h)


def t1():
    alpha = json.loads((S.ROOT / 'data/persist_size/rule.json').read_text())['alpha']
    kind = json.loads((S.ROOT / 'data/area_learn/cv_summary.json').read_text())['kind']
    fds = []
    for issues in A.SETS.values():
        fds += C.load_all(issues)
    scores, fold = A.oof_cell(fds)
    F = np.array([A.area_feats(fd, p) for fd, p in zip(fds, scores)])
    grp = np.array([fold[fd['meta']['group']] for fd in fds]); M = [fd['meta'] for fd in fds]
    y = np.array([A.target(m, kind) for m in M]); pr = np.zeros(len(y))
    for k in range(5):
        pr[grp == k] = A.ridge_pred(A.ridge_fit(F[grp != k], y[grp != k]), F[grp == k])
    caps = [len(fd['y_dom']) + len(fd['y_rest']) for fd in fds]
    lA = [A.to_n(p, m, kind, c) for p, m, c in zip(pr, M, caps)]
    pn = [A.persist_n(m, alpha) for m in M]
    ns = dict(plainA=[m['n_plain'] for m in M], learnedArea=lA, persist=pn,
              geo=[max(1, round(np.sqrt(a * b))) for a, b in zip(pn, lA)],
              persistFB=[l if m['rate_cells_h'] is None else p for m, p, l in zip(M, pn, lA)])
    d = A.arms(fds, scores, ns)
    ref = pd.read_csv(S.ROOT / 'data/area_learn/rows_cv.csv'); j = d.merge(ref, on=['issue', 'fire'])
    print('rows', len(d), len(ref), len(j), 'mismatch learnedArea_n', int((j.learnedArea_n_x != j.learnedArea_n_y).sum()), 'persist_hits', int((j.persist_hits_x != j.persist_hits_y).sum()), 'plainA_hits', int((j.plainA_hits_x != j.plainA_hits_y).sum()), flush=True)
    d['set'] = ['Aug 12-14' if m['issue'] >= '2026-08-12' else 'Aug 2-11' for m in M]
    d['has_rate'] = [m['rate_cells_h'] is not None for m in M]
    d.to_csv(OUT / 'rows_t1.csv', index=False)
    md = ['## Test 1: area blends (out of fold, development days; same arms/folds as entry 47, reproduces rows_cv.csv)', '',
          'geo = sqrt(persist n x learnedArea n); persistFB = persist where a recent rate exists, else learnedArea n (instead of n_plain). '
          f'Fire-days with a recent rate: {int(d.has_rate.sum())} of {len(d)}.', '']
    for name in ('Aug 2-11', 'Aug 12-14'):
        s = d[d.set == name]; arms = ['plainA', 'learnedArea', 'persist', 'geo', 'persistFB']
        t = pd.DataFrame({a: dict(mean_IoU=s[f'{a}_iou'].mean(), pooled_IoU=pooled(s, a), area_ratio_pooled=s[f'{a}_n'].sum() / s.n_obs.sum()) for a in arms}).T
        md += [f'### {name} (n = {len(s)})', '', t.round(3).to_markdown(), '']
        for a in ('geo', 'persistFB'):
            for b in ('plainA', 'persist'):
                md.append(f'- mean IoU {a} - {b}: {ci(s[f"{a}_iou"], s[f"{b}_iou"])}')
        md.append('')
    (OUT / 'results_t1.md').write_text('\n'.join(md)); print('\n'.join(md))


def t2():
    k = json.loads((S.ROOT / 'data/worstcase_tail/rule.json').read_text())['k']
    alpha = json.loads((S.ROOT / 'data/persist_size/rule.json').read_text())['alpha']
    fds = []
    for i in DAYS:
        fds += C.load_all([i])
    rows = []
    for fd in fds:
        m = fd['meta']; cur = np.arange(len(fd['y_dom'])); cap = m['n_cand']
        a35 = round(m['A_km2'] / m['cell']); rate = m['rate_cells_h']
        wcp = max(a35, round(k * rate * 12)) if rate else a35  # entry-42 worst case A'
        r = dict(issue=m['issue'], fire=m['fire'], n_obs=m['n_obs'], n_plain=m['n_plain'], cell=m['cell'], size=m['size_km2'])
        for lab, n in [('wcp', wcp), ('floorPlain', max(wcp, m['n_plain'])), ('floorPersist', max(wcp, A.persist_n(m, alpha)))]:
            n = int(min(n, cap)); r[f'{lab}_n'] = n; r[f'{lab}_hits'] = C.hits_at(fd, cur, n)
        rows.append(r)
    d = pd.DataFrame(rows); d.to_csv(OUT / 'rows_t2.csv', index=False)
    big = d.n_obs >= d.n_obs.quantile(0.9)
    md = ['## Test 2: worst-case floor A\'\' = max(A\', most-likely n) (Aug 2-14, development; current cell order, as worstcase_tail)', '',
          f"A' = max(A_entry35, k x rate x 12 h), k = {k:.2f}. floorPlain: most-likely n = n_plain (adj1 reach, the demo's most-likely area); "
          f'floorPersist: n = persist n. Capture = hits / observed growth cells. n = {len(d)} fire-days; '
          f"A' < n_plain on {(d.wcp_n < d.n_plain).sum()}.", '']
    t = []
    for lab, x in [('all', d), ('big (top 10% growth)', d[big]), ('rest', d[~big])]:
        r = dict(group=lab, n=len(x))
        for a in ('wcp', 'floorPlain', 'floorPersist'):
            r[f'{a} capture pooled'] = x[f'{a}_hits'].sum() / x.n_obs.sum(); r[f'{a} ge80'] = (x[f'{a}_hits'] / x.n_obs >= .8).mean()
            r[f'{a} area/obs'] = x[f'{a}_n'].sum() / x.n_obs.sum()
        t.append(r)
    md += [pd.DataFrame(t).round(3).to_markdown(index=False), '']
    cap = lambda a, x=d: x[f'{a}_hits'] / x.n_obs
    for a in ('floorPlain', 'floorPersist'):
        md.append(f"- capture per fire-day {a} - A': {ci(cap(a), cap('wcp'))}")
        md.append(f"- area per fire-day (n / observed) {a} - A': {ci(d[f'{a}_n'] / d.n_obs, d.wcp_n / d.n_obs)}")
    (OUT / 'results_t2.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


def fit(fds, cols=None):
    cols = cols or C.FEATS; ix = [C.FEATS.index(c) for c in cols]
    import zlib
    parts = [C.sample(fd, zlib.crc32(fd['meta']['fire'].encode())) for fd in fds]
    X = np.concatenate([p[0] for p in parts])[:, ix]; y = np.concatenate([p[1] for p in parts]); w = np.concatenate([p[2] for p in parts])
    ds = lgb.Dataset(X, y, weight=w * len(parts), feature_name=cols, categorical_feature=['fbfm40'] if 'fbfm40' in cols else [], free_raw_data=False)
    P = dict(C.PARAMS, num_threads=8)
    mdl = lgb.train(P, ds, C.ROUNDS); return lambda X_: mdl.predict(X_[:, ix])


def plain_iou(fds, scores):
    out = []
    for fd, s in zip(fds, scores):
        m = fd['meta']; h = C.hits_at(fd, np.argsort(-s, kind='stable'), m['n_plain'])
        out.append(h / (m['n_plain'] + m['n_obs'] - h))
    return np.array(out)


def t3():
    fds = []
    for i in DAYS:
        fds += C.load_all([i])
    day = np.array([fd['meta']['issue'] for fd in fds]); fire = np.array([fd['meta']['group'] for fd in fds])
    res = {a: np.full(len(fds), np.nan) for a in ('allOther_exFire', 'before_exFire', 'before_sameFire')}
    for dd in sorted(set(day))[1:]:
        te = np.flatnonzero(day == dd); tf = set(fire[te])
        for arm, sel in [('allOther_exFire', lambda i: day[i] != dd and fire[i] not in tf),
                         ('before_exFire', lambda i: day[i] < dd and fire[i] not in tf),
                         ('before_sameFire', lambda i: day[i] < dd)]:
            tr = [fds[i] for i in range(len(fds)) if sel(i)]
            pred = fit(tr); sub = [fds[i] for i in te]
            res[arm][te] = plain_iou(sub, [pred(f['X']) for f in sub]); print(dd, arm, len(tr), flush=True)
    d = pd.DataFrame(dict(issue=day, fire=[fd['meta']['fire'] for fd in fds], **res)); d = d[d.issue > '2026-08-02']
    d.to_csv(OUT / 'rows_t3.csv', index=False)
    md = ['## Test 3: leave-one-day-out for the cell order, mean IoU at plainA n (Aug 3-14 held-out days, development; Aug 2 has no earlier day)', '',
          'allOther_exFire = train on every other dev day, minus fires present on the held-out day; before_exFire = train only on earlier days, same fire exclusion; '
          'before_sameFire = earlier days, same fires allowed (what a real deployment has). Frozen model.txt (Aug 2-7) shown for reference only on days after Aug 7 is NOT in-sample.', '',
          pd.DataFrame({a: [d[a].mean()] for a in res}, index=['mean IoU']).round(3).to_markdown(), '', f'n = {len(d)} fire-days', '']
    md.append(f'- allOther_exFire - before_exFire: {ci(d.allOther_exFire, d.before_exFire)}')
    md.append(f'- allOther_exFire - before_sameFire: {ci(d.allOther_exFire, d.before_sameFire)}')
    md.append(f'- before_sameFire - before_exFire: {ci(d.before_sameFire, d.before_exFire)}')
    for lab, s in [('Aug 3-7', d[d.issue <= '2026-08-07']), ('Aug 8-14', d[d.issue > '2026-08-07'])]:
        md.append(f'- {lab} (n={len(s)}) allOther_exFire - before_exFire: {ci(s.allOther_exFire, s.before_exFire)}')
    (OUT / 'results_t3.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


def t4():
    fds = []
    for i in DAYS:
        fds += C.load_all([i])
    fold = A.folds_for(fds); g = np.array([fold[fd['meta']['group']] for fd in fds])
    sets = {'full': None, 'no toa_min_h, frac_reach': [c for c in C.FEATS if c not in ('toa_min_h', 'frac_reach')],
            'no ELMFIRE (also toa_adj1_h)': [c for c in C.FEATS if c not in ('toa_min_h', 'frac_reach', 'toa_adj1_h')]}
    res = {}
    for name, cols in sets.items():
        sc = [None] * len(fds)
        for k in range(5):
            pred = fit([fd for fd, gg in zip(fds, g) if gg != k], cols)
            for i, fd in enumerate(fds):
                if g[i] == k:
                    sc[i] = pred(fd['X'])
        res[name] = plain_iou(fds, sc); print(name, res[name].mean(), flush=True)
    d = pd.DataFrame(res); d['issue'] = [fd['meta']['issue'] for fd in fds]; d.to_csv(OUT / 'rows_t4.csv', index=False)
    md = ['## Test 4: feature ablation for the cell order (5-fold OOF by fire over Aug 2-14, development), mean IoU at plainA n', '',
          pd.DataFrame({a: [d[a].mean()] for a in res}, index=['mean IoU']).round(3).to_markdown(), f'\nn = {len(d)} fire-days', '']
    for a in list(res)[1:]:
        md.append(f'- {a} - full: {ci(d[a], d["full"])}')
    (OUT / 'results_t4.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


{'t1': t1, 't2': t2, 't3': t3, 't4': t4}[sys.argv[1]]()
