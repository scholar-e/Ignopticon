#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Learned per-cell ordering: which cells burn in the next 12 h, as a score that replaces "earliest ensemble arrival, then
distance" (worstcase_calibrate.order_for w = 1) inside a truth-free domain. Sizing is unchanged; only where.

Domain (no truth used): the first max(2 x A_entry35, cells any member reaches in 12 h) candidate cells (burnable & ~start) of
the current order. Learned order = domain sorted by score, then the rest in the current order.
Features per domain cell: ensemble earliest arrival h, share of members reaching in 12 h, adj1 arrival h, distance to start
km, distance / sqrt(size), distance to VIIRS hot cells of the 12 h before issue (associated-observed frames, time <= issue),
distance to the last ~24 h of FEDS growth and cos angle to its direction (persist_size.recent_perims), FBFM40, slope,
canopy cover, log size, log recent rate. Label: in FEDS +12 h (where_skill.truth_start), burnable.
LightGBM binary, each fire-day weighs 1 (all positives up to 5000 + 10000 domain negatives sampled, reweighted).

  cell_rank.py features ISSUE...   features per fire-day (where_skill manifests) -> data/cell_rank/feat/DAY/FIRE.npz
  cell_rank.py cv                  Aug 2-7, 5 folds grouped by fire id (the same fire on other days in the same fold),
                                   out-of-fold learned vs current order at equal area -> results_cv.md
  cell_rank.py freeze              train on all Aug 2-7 -> model.txt, rule.json (refuses to overwrite)
  cell_rank.py test                Aug 8-11 once with the frozen model -> results_0811.md
"""
import datetime as dt, json, logging, os, sys, zlib
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['WORSTCASE_OUT'] = 'data/worstcase3'
import worstcase_calibrate as wc
import persist_size as S
from selfcal_adj import load_toa
from elmfire_perimeters import utc

ROOT = S.ROOT
OUT = ROOT / 'data/cell_rank'; FEAT = OUT / 'feat'; FEAT.mkdir(parents=True, exist_ok=True)
H = 12
FEATS = ['toa_min_h', 'frac_reach', 'toa_adj1_h', 'dist_km', 'dist_rel', 'hot_dist_km', 'grow_dist_km', 'grow_cos',
         'fbfm40', 'slope', 'cc', 'log_size', 'log_rate']
DEV = [f'2026-08-0{d}T12:00' for d in range(2, 8)]
TEST = [f'2026-08-{d:02d}T12:00' for d in range(8, 12)]
PARAMS = dict(objective='binary', learning_rate=0.05, num_leaves=31, min_data_in_leaf=200, feature_fraction=0.8,
              bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, verbose=-1, num_threads=4, seed=0,
              deterministic=True, force_row_wise=True)  # 2026-12-17: repeatable runs (entry 55); earlier frozen models trained without these
ROUNDS = 300
cal = wc.params()
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'cell_rank.log')], force=True)
log = logging.getLogger('cell_rank')


def edt_km(mask, res):
    from scipy.ndimage import distance_transform_edt
    return distance_transform_edt(~mask, sampling=res) / 1000 if mask.any() else None


def features(fire, base, issue, truth=True, keep_order=False):
    """truth=False: no +12 h perimeter needed (operational export), labels all False. keep_order: also return the
    current order o, n_dom and the grid (for learned_mask)."""
    P = wc.load(fire, str(base), truth=truth)
    if P is None:
        return None
    O = (wc.observed(P) if truth else np.zeros(P['toa'].shape, bool)) & P['burnable']
    shape, res, tf, crs = P['toa'].shape, P['res'], P['tf'], P['crs']
    toas = []
    for d in P['used']:
        t, v, *_ = load_toa(d)
        toas.append(np.where(v & (t > 0) & (t <= H * 3600), t / 3600, np.nan).astype('float32'))
    T = np.stack(toas)
    c, p, A = wc.area_for(P['size_km2'], cal)
    o = wc.order_for(P, 1.0)
    reach_any = np.isfinite(T).any(0).ravel()[o]
    n_dom = int(min(len(o), max(round(2 * A / P['cell']), reach_any.sum())))
    dom, rest = o[:n_dom], o[n_dom:]
    rr, cc_ = np.unravel_index(dom, shape)

    # hot cells of the 12 h before issue (the observed file also holds later frames: filtered by time)
    from pyproj import Transformer
    issue_t = utc(issue)
    _, obs_path, _ = S.W.fire_inputs(fire)
    obs = json.loads(Path(obs_path).read_text())
    hot = np.zeros(shape, bool)
    pr = Transformer.from_crs('EPSG:4326', crs, always_xy=True)
    for f in obs['frames']:
        if issue_t - dt.timedelta(hours=H) <= utc(f['time']) <= issue_t and f['cells']:
            xy = np.array([cell[:2] for cell in f['cells']])
            x, y = pr.transform(xy[:, 0], xy[:, 1])
            col, row = ~tf * (np.asarray(x), np.asarray(y))
            row, col = np.floor(row).astype(int), np.floor(col).astype(int)
            ok = (row >= 0) & (row < shape[0]) & (col >= 0) & (col < shape[1])
            hot[row[ok], col[ok]] = True
    hot_d = edt_km(hot, res)

    rp = S.recent_perims(fire, shape, tf, crs)
    grow_d = grow_cos = None; rate = None
    if rp is not None:
        a0, a1, hours = rp
        g = a1 & ~a0
        rate = float((g & P['burnable']).sum()) / hours
        grow_d = edt_km(g, res)
        if g.any() and a0.any():
            gy, gx = np.argwhere(g).mean(0); sy, sx = np.argwhere(P['start']).mean(0)
            vy, vx = gy - sy, gx - sx; nv = np.hypot(vy, vx)
            if nv > 0:
                dy, dx = rr - sy, cc_ - sx; nd = np.hypot(dy, dx); nd[nd == 0] = 1
                grow_cos = (dy * vy + dx * vx) / (nd * nv)
    import rasterio
    with rasterio.open(S.W.landscape_path(fire)) as src:
        L = src.read([2, 4, 5])
    dist = P['dist'].ravel()[dom] / 1000
    nan = np.full(n_dom, np.nan, 'float32')
    X = np.column_stack([
        np.nanmin(np.where(np.isfinite(T), T, np.inf), 0).ravel()[dom].clip(max=1e9),
        np.isfinite(T).mean(0).ravel()[dom],
        T[0].ravel()[dom],
        dist, dist / np.sqrt(max(P['size_km2'], 1e-3)),
        nan if hot_d is None else hot_d.ravel()[dom],
        nan if grow_d is None else grow_d.ravel()[dom],
        nan if grow_cos is None else grow_cos,
        L[1].ravel()[dom], L[0].ravel()[dom], L[2].ravel()[dom],
        np.full(n_dom, np.log(P['size_km2'] + 1e-3)),
        np.full(n_dom, np.nan if rate is None else np.log(rate * P['cell'] + 1e-4)),
    ]).astype('float32')
    X[X[:, 0] > 1e8, 0] = np.nan
    adj1 = np.isfinite(T[0]).ravel()[o]
    Ob = O.ravel()
    meta = dict(issue=issue[:10], fire=fire, group=fire.split('-')[-1], cls=c, size_km2=P['size_km2'], cell=P['cell'],
                A_km2=A, n_dom=n_dom, n_cand=len(o), n_obs=int(Ob[o].sum()), n_plain=int(adj1.sum()),
                plain_hits=int((adj1 & Ob[o]).sum()), members=len(P['used']), rate_cells_h=rate)
    if keep_order:
        return meta, X, o, n_dom, P
    return meta, X, Ob[dom], Ob[rest]


def learned_mask(fire, base, issue, model=None, n_cells=None):
    """best-guess growth mask (bool grid, start excluded) from the frozen model: the first n_cells (default: the adj1 12 h
    reach count, i.e. the area ELMFIRE gives) of the learned order. Returns (mask, meta, P) or None. No truth used."""
    if model is None:
        import lightgbm as lgb
        model = lgb.Booster(model_file=str(OUT / 'model.txt'))
    r = features(fire, base, issue, truth=False, keep_order=True)
    if r is None:
        return None
    meta, X, o, n_dom, P = r
    order = np.concatenate([o[:n_dom][np.argsort(-model.predict(X), kind='stable')], o[n_dom:]])
    n = meta['n_plain'] if n_cells is None else int(n_cells)
    mask = np.zeros(P['toa'].size, bool); mask[order[:n]] = True
    return mask.reshape(P['toa'].shape), meta, P


def cmd_features(issues):
    for issue in issues:
        S.set_issue(issue); wc.ws.ISSUE, wc.ws.DAY, wc.ws.MULTI = S.W.ISSUE, S.W.DAY, S.W.MULTI
        d = FEAT / issue[:10].replace('-', ''); d.mkdir(exist_ok=True)
        for fire, base in S.fires_for(issue):
            out = d / f'{fire}.npz'
            if out.exists() or not (base / 'run.json').exists():
                continue
            try:
                r = features(fire, base, issue)
            except Exception as e:
                log.warning('%s %s failed: %r', issue[:10], fire, e); continue
            if r is None:
                continue
            meta, X, yd, yr = r
            np.savez_compressed(out, X=X, y_dom=yd, y_rest=np.packbits(yr), n_rest=len(yr), meta=json.dumps(meta))
            log.info('%s %s dom %d obs %d', issue[:10], fire, meta['n_dom'], meta['n_obs'])


def load_all(issues):
    out = []
    for issue in issues:
        for f in sorted((FEAT / issue[:10].replace('-', '')).glob('*.npz')):
            z = np.load(f)
            m = json.loads(str(z['meta']))
            if m['n_obs'] == 0:
                continue
            out.append(dict(meta=m, X=z['X'], y_dom=z['y_dom'], y_rest=np.unpackbits(z['y_rest'])[:int(z['n_rest'])].astype(bool)))
    return out


def sample(fd, seed):
    rng = np.random.default_rng(seed)
    y = fd['y_dom']; pos, neg = np.flatnonzero(y), np.flatnonzero(~y)
    ps = rng.choice(pos, min(len(pos), 5000), replace=False) if len(pos) else pos
    ns = rng.choice(neg, min(len(neg), 10000), replace=False) if len(neg) else neg
    w = np.concatenate([np.full(len(ps), len(pos) / max(len(ps), 1)), np.full(len(ns), len(neg) / max(len(ns), 1))])
    idx = np.concatenate([ps, ns])
    return fd['X'][idx], y[idx], w / w.sum()


def train(fds, cols=None):
    """cols: optional feature subset (screen.py t4 / ensemble_ablation.py); predict with X[:, [FEATS.index(c) for c in cols]]."""
    import lightgbm as lgb
    ix = [FEATS.index(c) for c in (cols or FEATS)]
    parts = [sample(fd, zlib.crc32(fd['meta']['fire'].encode())) for fd in fds]
    X = np.concatenate([p[0] for p in parts])[:, ix]; y = np.concatenate([p[1] for p in parts]); w = np.concatenate([p[2] for p in parts])
    ds = lgb.Dataset(X, y, weight=w * len(parts), feature_name=[FEATS[i] for i in ix], categorical_feature=['fbfm40'], free_raw_data=False)
    return lgb.train(PARAMS, ds, ROUNDS)


def hits_at(fd, order_dom, n):
    """hits of the first n cells: domain in order_dom, then the rest in the current order."""
    yd = fd['y_dom'][order_dom]; nd = len(yd)
    if n <= nd:
        return int(yd[:n].sum())
    return int(yd.sum() + fd['y_rest'][:n - nd].sum())


def evaluate(fds, scores):
    rows = []
    for fd, s in zip(fds, scores):
        m = fd['meta']; cur = np.arange(len(fd['y_dom'])); lrn = np.argsort(-s, kind='stable')
        r = dict(m); r['obs_km2'] = m['n_obs'] * m['cell']
        for lab, n in [('plainA', m['n_plain']), ('oracleA', m['n_obs']), ('wcA', int(min(m['n_cand'], round(m['A_km2'] / m['cell']))))]:
            for arm, od in [('cur', cur), ('lrn', lrn)]:
                h = hits_at(fd, od, n)
                r[f'{arm}_{lab}_hits'] = h; r[f'{lab}_n'] = n
                r[f'{arm}_{lab}_iou'] = h / (n + m['n_obs'] - h) if n + m['n_obs'] - h else 0.0
        r['plain_iou'] = m['plain_hits'] / (m['n_plain'] + m['n_obs'] - m['plain_hits'])
        rows.append(r)
    d = pd.DataFrame(rows)
    d['surprise'] = d.obs_km2 / (cal['a'] * d.size_km2 ** cal['b'])
    return d


def report(d, title, out):
    def block(x, label):
        r = dict(group=label, n=len(x), obs_km2=round(x.obs_km2.sum(), 1))
        for lab, metric in [('plainA', 'iou'), ('oracleA', 'iou'), ('wcA', 'capture')]:
            for arm in ('cur', 'lrn'):
                h = x[f'{arm}_{lab}_hits']
                if metric == 'iou':
                    r[f'{lab} {arm} mean IoU'] = x[f'{arm}_{lab}_iou'].mean()
                    r[f'{lab} {arm} pooled IoU'] = h.sum() / (x[f'{lab}_n'].sum() + x.n_obs.sum() - h.sum())
                else:
                    r[f'wc {arm} capture'] = h.sum() / x.n_obs.sum()
                    r[f'wc {arm} ge80'] = (h / x.n_obs >= 0.8).mean()
        return r
    big = d.obs_km2 >= d.obs_km2.quantile(0.9); sur = d.surprise >= d.surprise.quantile(0.9)
    t = pd.DataFrame([block(d, 'all'), block(d[big], 'big (top 10% growth)'), block(d[sur], 'surprise (top 10% growth / G)'),
                      block(d[~big], 'rest')]).set_index('group').T
    md = [title, '', 'cur = earliest ensemble arrival then distance (entry 35 order); lrn = learned score inside the domain. '
          'plainA = area of the adj1 12 h reach; oracleA = observed growth area (truth, ceiling); wcA = entry-35 worst-case area '
          '(graded on capture; ge80 = share of fire-days >= 80%). plain adj1 as run: mean IoU '
          f'{d.plain_iou.mean():.3f}.', '', t.round(3).to_markdown(), '']
    for lab in ('plainA', 'oracleA'):
        b = S.boot(d[f'lrn_{lab}_iou'], d[f'cur_{lab}_iou'])
        md.append(f'- {lab} mean IoU lrn - cur: {b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}], better {b[3]}, worse {b[4]}')
    cap = lambda a: d[f'{a}_wcA_hits'] / d.n_obs
    b = S.boot(cap('lrn'), cap('cur'))
    md.append(f'- wcA capture per fire-day lrn - cur: {b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}], better {b[3]}, worse {b[4]}')
    for g, q in [('big', big), ('surprise', sur)]:
        b = S.boot(cap('lrn')[q], cap('cur')[q])
        md.append(f'- wcA capture {g}: {b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}], better {b[3]}, worse {b[4]}')
    (OUT / out).write_text('\n'.join(md) + '\n')
    print('\n'.join(md))


def selfcheck(d):
    """the current-order worst case must reproduce worstcase_tail's Aug 6-7 numbers (same loader, order, area)."""
    ref = pd.read_csv(ROOT / 'data/worstcase_tail/rows_0607.csv')
    j = d.merge(ref, on=['issue', 'fire'])
    if len(j):
        err = np.abs(j.cur_wcA_hits * j.cell - j.wc_hit_km2).max()
        assert err < 1e-6, f'current-order worst case differs from worstcase_tail by {err} km2'
        log.info('selfcheck: %d Aug 6-7 fire-days match worstcase_tail', len(j))


def cmd_cv():
    fds = load_all(DEV)
    groups = sorted({fd['meta']['group'] for fd in fds})
    fold = {g: i % 5 for i, g in enumerate(np.random.default_rng(0).permutation(groups))}
    scores = [None] * len(fds)
    for k in range(5):
        tr = [fd for fd in fds if fold[fd['meta']['group']] != k]
        model = train(tr)
        for i, fd in enumerate(fds):
            if fold[fd['meta']['group']] == k:
                scores[i] = model.predict(fd['X'])
        log.info('fold %d trained on %d fire-days', k, len(tr))
    d = evaluate(fds, scores); selfcheck(d)
    d.to_csv(OUT / 'rows_cv.csv', index=False)
    report(d, f'# Learned cell order, Aug 2-7 out-of-fold (5 folds by fire; in-sample days), n = {len(d)} fire-days', 'results_cv.md')
    imp = pd.Series(train(fds).feature_importance('gain'), FEATS).sort_values(ascending=False)
    print('gain importance (all Aug 2-7):', (imp / imp.sum()).round(3).to_dict())


def cmd_freeze():
    rule = OUT / 'rule.json'
    if rule.exists():
        sys.exit(f'{rule} exists: the rule is frozen')
    fds = load_all(DEV)
    train(fds).save_model(str(OUT / 'model.txt'))
    rule.write_text(json.dumps(dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), feats=FEATS, params=PARAMS,
                                    rounds=ROUNDS, trained_on='Aug 2-7 12Z where_skill fire-days', n=len(fds), doc=__doc__), indent=1))
    print(rule.read_text())


def cmd_test():
    import lightgbm as lgb
    model = lgb.Booster(model_file=str(OUT / 'model.txt'))
    fds = load_all(TEST)
    d = evaluate(fds, [model.predict(fd['X']) for fd in fds])
    d.to_csv(OUT / 'rows_0811.csv', index=False)
    report(d, f'# Learned cell order, Aug 8-11 (scored once, model frozen {json.loads((OUT / "rule.json").read_text())["frozen"]}), '
              f'n = {len(d)} fire-days', 'results_0811.md')


DAILY = OUT / 'daily'
DPARAMS = PARAMS  # daily models (entry 49); PARAMS is now deterministic too


def prior_issues(issue):
    """every cached issue day strictly before issue's day (a day-D model never sees day D or later)."""
    day = issue[:10].replace('-', '')
    return [f'{d.name[:4]}-{d.name[4:6]}-{d.name[6:]}T12:00' for d in sorted(FEAT.iterdir()) if d.name < day]


def cmd_daily(issues):
    import lightgbm as lgb
    DAILY.mkdir(exist_ok=True)
    for issue in issues:
        fds = load_all(prior_issues(issue))
        assert all(fd['meta']['issue'][:10] < issue[:10] for fd in fds), 'training data from the issue day or later'
        parts = [sample(fd, zlib.crc32(fd['meta']['fire'].encode())) for fd in fds]
        X = np.concatenate([p[0] for p in parts]); y = np.concatenate([p[1] for p in parts]); w = np.concatenate([p[2] for p in parts])
        ds = lgb.Dataset(X, y, weight=w * len(parts), feature_name=FEATS, categorical_feature=['fbfm40'], free_raw_data=False)
        lgb.train(DPARAMS, ds, ROUNDS).save_model(str(DAILY / f'model_{issue[:10].replace("-", "")}.txt'))
        log.info('daily model %s trained on %d fire-days', issue[:10], len(fds))


def cmd_test_daily(issues, title='Frozen model.txt vs daily-retrained model'):
    import lightgbm as lgb
    frozen = lgb.Booster(model_file=str(OUT / 'model.txt'))
    fds, sc_f, sc_d = [], [], []
    for issue in issues:
        f = load_all([issue]); m = lgb.Booster(model_file=str(DAILY / f'model_{issue[:10].replace("-", "")}.txt'))
        fds += f; sc_f += [frozen.predict(fd['X']) for fd in f]; sc_d += [m.predict(fd['X']) for fd in f]
    df, dd = evaluate(fds, sc_f), evaluate(fds, sc_d)
    d = df.copy(); d['daily_hits'] = dd.lrn_plainA_hits; d['daily_iou'] = dd.lrn_plainA_iou
    d.to_csv(OUT / f'rows_daily_{issues[0][5:10].replace("-", "")}_{issues[-1][5:10].replace("-", "")}.csv', index=False)
    n, nobs = d.plainA_n.values, d.n_obs.values; rng = np.random.default_rng(0); idx = rng.integers(0, len(d), (2000, len(d)))
    pooled = lambda h, i: h[i].sum() / (n[i].sum() + nobs[i].sum() - h[i].sum())
    hf, hd = d.lrn_plainA_hits.values, d.daily_hits.values
    pb = np.array([pooled(hd, i) - pooled(hf, i) for i in idx])
    b = S.boot(d.daily_iou, d.lrn_plainA_iou)
    md = [f'# {title}, n = {len(d)} fire-days, issues {issues[0][:10]}..{issues[-1][:10]}, IoU at plainA n', '',
          f'- current order (entry 35) mean IoU {d.cur_plainA_iou.mean():.3f}',
          f'- frozen model.txt: mean {d.lrn_plainA_iou.mean():.3f}, pooled {pooled(hf, np.arange(len(d))):.3f}',
          f'- daily model: mean {d.daily_iou.mean():.3f}, pooled {pooled(hd, np.arange(len(d))):.3f}',
          f'- mean IoU daily - frozen: {b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}], better {b[3]}, worse {b[4]}',
          f'- pooled IoU daily - frozen: {np.mean(pb):+.3f} [{np.percentile(pb, 2.5):+.3f}, {np.percentile(pb, 97.5):+.3f}]']
    print('\n'.join(md)); (OUT / f'results_daily_{issues[0][5:10].replace("-", "")}_{issues[-1][5:10].replace("-", "")}.md').write_text('\n'.join(md) + '\n')


if __name__ == '__main__':
    a = sys.argv[1:]
    {'features': lambda: cmd_features(a[1:]), 'cv': cmd_cv, 'freeze': cmd_freeze, 'test': cmd_test,
     'daily': lambda: cmd_daily(a[1:]), 'test-daily': lambda: cmd_test_daily(a[1:])}[a[0]]()
