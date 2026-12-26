#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Base-model screening on existing runs, Aug 2-30 (development only: every one of these days has been a test day once).
No new ELMFIRE runs. Cell order = cell_rank recipe, 5 folds grouped by fire id (area_learn.folds_for), unless stated.

  anatomy          where the learned order loses: domain cap, distance / hot-cell bins, learning curve, model settings
  feats            extra truth-free per-cell features -> data/screen2/feat/DAY/FIRE.npz (aligned with cell_rank's domain cells)
  cv               feature groups and score smoothing, out of fold

Yardsticks per fire-day, all with the learned order: IoU at the observed growth area (location only, a ceiling) and at the
persistence area (entry 39, alpha 3; truth-free)."""
import json, logging, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cell_rank as C, area_learn as A, persist_size as S

OUT = C.ROOT / 'data/screen2'; OUT.mkdir(parents=True, exist_ok=True)
log = logging.getLogger('screen2')
DAYS = [f'2026-08-{d:02d}T12:00' for d in range(2, 31)]
ALPHA = 3.0


def iou(h, n, n_obs):
    return h / (n + n_obs - h) if n + n_obs - h else 0.0


def score_rows(fds, scores):
    """per fire-day IoU of a score at the observed area ('orc') and the persistence area ('per')."""
    rows = []
    for fd, s in zip(fds, scores):
        m = fd['meta']; od = np.argsort(-s, kind='stable'); cap = len(fd['y_dom']) + len(fd['y_rest'])
        n_per = min(cap, A.persist_n(m, ALPHA))
        rows.append(dict(orc=iou(C.hits_at(fd, od, m['n_obs']), m['n_obs'], m['n_obs']),
                         per=iou(C.hits_at(fd, od, n_per), n_per, m['n_obs'])))
    return pd.DataFrame(rows)


def oof(fds, fold, params=None, rounds=None, cols=None, keep=None, X=None):
    """out-of-fold scores. keep: optional set of training groups (learning curve). X: optional per-fire-day matrices replacing fd['X']."""
    scores = [None] * len(fds)
    for k in range(5):
        tr = [i for i, fd in enumerate(fds) if fold[fd['meta']['group']] != k and (keep is None or fd['meta']['group'] in keep)]
        assert not {fds[i]['meta']['group'] for i in tr} & {fd['meta']['group'] for fd in fds if fold[fd['meta']['group']] == k}
        model = train([fds[i] for i in tr], None if X is None else [X[i] for i in tr], params, rounds, cols)
        for i, fd in enumerate(fds):
            if fold[fd['meta']['group']] == k:
                scores[i] = model.predict((fd['X'] if X is None else X[i])[:, cols] if cols is not None else (fd['X'] if X is None else X[i]))
    return scores


def train(fds, Xs=None, params=None, rounds=None, cols=None):
    """cell_rank.train with optional replacement matrices / parameters (same sampling seeds and weights)."""
    import lightgbm as lgb, zlib
    parts = []
    for j, fd in enumerate(fds):
        g = fd if Xs is None else dict(fd, X=Xs[j])
        parts.append(C.sample(g, zlib.crc32(fd['meta']['fire'].encode())))
    X = np.concatenate([p[0] for p in parts]); y = np.concatenate([p[1] for p in parts]); w = np.concatenate([p[2] for p in parts])
    used = list(range(X.shape[1])) if cols is None else list(cols); fb = C.FEATS.index('fbfm40')
    if cols is not None:
        X = X[:, cols]
    cat = [used.index(fb)] if fb in used else []
    ds = lgb.Dataset(X, y, weight=w * len(parts), categorical_feature=cat, free_raw_data=False)
    return lgb.train(dict(C.PARAMS, num_threads=14, **(params or {})), ds, rounds or C.ROUNDS)


def line(name, r, base=None):
    s = f'| {name} | {r.orc.mean():.3f} | {r.per.mean():.3f} |'
    if base is not None:
        for k in ('orc', 'per'):
            b = S.boot(r[k], base[k]); s += f' {b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}] {b[3]}/{b[4]} |'
    else:
        s += ' | |'
    return s


HEAD = ['| variant | IoU at observed area | IoU at persistence area | diff vs base, observed area (better/worse) | diff vs base, persistence area |', '|---|---|---|---|---|']


def cmd_anatomy():
    fds = C.load_all(DAYS); fold = A.folds_for(fds)
    log.info('%d fire-days, %d fires', len(fds), len({fd['meta']['group'] for fd in fds}))
    base_s = oof(fds, fold); base = score_rows(fds, base_s)
    L = [f'# Anatomy of the learned cell order, Aug 2-30, out of fold by fire (development; n = {len(fds)} fire-days)', '']
    # 1. domain cap and bins
    tot = sum(fd['meta']['n_obs'] for fd in fds); indom = sum(int(fd['y_dom'].sum()) for fd in fds)
    capr = np.array([fd['y_dom'].sum() / fd['meta']['n_obs'] for fd in fds])
    cur = np.mean([iou(C.hits_at(fd, np.arange(len(fd['y_dom'])), fd['meta']['n_obs']), fd['meta']['n_obs'], fd['meta']['n_obs']) for fd in fds])
    L += [f'- Observed growth inside the domain: pooled {indom / tot:.3f}, mean per fire-day {capr.mean():.3f}; fire-days with under half inside: {(capr < .5).mean():.3f}.',
          f'- Mean IoU at the observed area: physics order {cur:.3f}, learned {base.orc.mean():.3f}; if every in-domain growth cell ranked first {np.mean([c / (2 - c) for c in capr]):.3f}.', '']
    bins = {'dist_km': (3, [0, .1, .2, .4, .8, 1.6, 1e9]), 'hot_dist_km': (5, [0, .2, .5, 1, 2, 5, 1e9]), 'grow_dist_km': (6, [0, .1, .2, .5, 1, 2, 1e9])}
    for name, (col, edges) in bins.items():
        obs = np.zeros(len(edges)); hit = np.zeros(len(edges)); marked = np.zeros(len(edges))
        for fd, s in zip(fds, base_s):
            n = min(fd['meta']['n_obs'], len(s)); top = np.zeros(len(s), bool); top[np.argsort(-s, kind='stable')[:n]] = True
            x = fd['X'][:, col]; b = np.where(np.isnan(x), len(edges) - 1, np.digitize(x, edges[1:-1]))
            w = 1 / fd['meta']['n_obs']   # each fire-day weighs 1
            np.add.at(obs, b, fd['y_dom'] * w); np.add.at(hit, b, (fd['y_dom'] & top) * w); np.add.at(marked, b, top * w)
        L += [f'## Growth by {name} (in-domain cells; each fire-day weight 1; top-N at the observed area)', '',
              '| bin | share of observed growth | caught | precision of marked |', '|---|---|---|---|']
        lab = [f'{a:g}-{b:g}' for a, b in zip(edges[:-2], edges[1:-1])] + [f'>{edges[-2]:g}', 'missing']
        for i in range(len(edges)):
            if obs[i] > 0 or marked[i] > 0:
                L.append(f'| {lab[i]} | {obs[i] / len(fds):.3f} | {hit[i] / max(obs[i], 1e-9):.3f} | {hit[i] / max(marked[i], 1e-9):.3f} |')
        L.append('')
    # 2. by observed growth size and fire size
    for name, v, edges in [('observed growth km2', np.array([fd['meta']['n_obs'] * fd['meta']['cell'] for fd in fds]), [0, .1, .5, 2, 10, 1e9]),
                           ('fire size km2', np.array([fd['meta']['size_km2'] for fd in fds]), [0, 10, 100, 1e9])]:
        L += [f'## Location skill by {name}', '', '| bin | fire-days | physics order | learned | in-domain share |', '|---|---|---|---|---|']
        curv = np.array([iou(C.hits_at(fd, np.arange(len(fd['y_dom'])), fd['meta']['n_obs']), fd['meta']['n_obs'], fd['meta']['n_obs']) for fd in fds])
        for a, b in zip(edges[:-1], edges[1:]):
            q = (v >= a) & (v < b)
            L.append(f'| {a:g}-{b:g} | {q.sum()} | {curv[q].mean():.3f} | {base.orc[q].mean():.3f} | {capr[q].mean():.3f} |')
        L.append('')
    (OUT / 'anatomy.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))
    # 3. learning curve and settings
    T = ['## Learning curve and model settings (same folds; diff vs base, paired bootstrap by fire-day)', ''] + HEAD + [line('base (300 rounds, 31 leaves)', base)]
    groups = sorted({fd['meta']['group'] for fd in fds}); rng = np.random.default_rng(0); perm = rng.permutation(groups)
    for frac in (.25, .5):
        keep = set(perm[:int(len(perm) * frac)])
        T.append(line(f'{int(frac * 100)}% of training fires', score_rows(fds, oof(fds, fold, keep=keep)), base)); log.info(T[-1])
    for name, p, r in [('1000 rounds', {}, 1000), ('100 rounds', {}, 100), ('127 leaves', dict(num_leaves=127), None), ('15 leaves', dict(num_leaves=15), None),
                       ('min leaf 1000', dict(min_data_in_leaf=1000), None), ('lr 0.02, 1000 rounds', dict(learning_rate=.02), 1000)]:
        T.append(line(name, score_rows(fds, oof(fds, fold, p, r)), base)); log.info(T[-1])
    (OUT / 'anatomy.md').write_text('\n'.join(L + T) + '\n'); log.info('\n' + '\n'.join(T))


# ---- extra per-cell features (truth-free: only frames and perimeters at or before the issue, the issue-time HRRR run, static layers)
EXTRA = {'hot': ['hot3_d', 'hot6_d', 'hot24_d', 'hot48_d', 'frp_s', 'frp_l', 'log_nhot12', 'log_frp12', 'hot_trend'],
         'grow': ['grow2_d', 'log_rate2', 'accel', 'adv12_km', 'dist_over_adv', 'dist_over_even', 'log_perim_km'],
         'wind': ['wind_cos', 'wind_align', 'ws_mean', 'ws_max', 'm1_mean', 'm100'],
         'terrain': ['dz_m', 'grade', 'burn_frac'],
         'heat2': ['frp_xs', 'frp24_s', 'frp48_s', 'bins48'],                                   # second batch, added after the first cv
         'seg': ['seg_frp_s', 'seg_frp_l', 'seg_hot_d', 'seg_frp24_s', 'seg_bins48']}            # same, at the nearest perimeter point
ENAMES = [n for g in EXTRA.values() for n in g]
FEAT2 = OUT / 'feat_v2'


def extra(fire, base, issue):
    import datetime as dt, rasterio
    from pyproj import Transformer
    from scipy.ndimage import distance_transform_edt, gaussian_filter, uniform_filter, binary_erosion, maximum_filter
    r = C.features(fire, base, issue, truth=True, keep_order=True)
    if r is None:
        return None
    meta, X, o, n_dom, P = r
    dom = o[:n_dom]; shape, res, tf, crs = P['toa'].shape, P['res'], P['tf'], P['crs']
    start = P['start']; issue_t = C.utc(issue); km = lambda m: C.edt_km(m, res)
    at = lambda g: np.full(n_dom, np.nan, 'float32') if g is None else g.ravel()[dom]
    F = {}
    # hot cells by recency, FRP density
    _, obs_path, wx = S.W.fire_inputs(fire)
    obs = json.loads(Path(obs_path).read_text()); pr = Transformer.from_crs('EPSG:4326', crs, always_xy=True)

    def hot_grid(h0, h1):
        """detections with issue-h0 <= time <= issue-h1 -> (mask, FRP grid, count)."""
        hot = np.zeros(shape, bool); frp = np.zeros(shape, 'float32'); n = 0
        for f in obs['frames']:
            t = C.utc(f['time'])
            assert t.tzinfo == issue_t.tzinfo
            if issue_t - dt.timedelta(hours=h0) <= t <= issue_t - dt.timedelta(hours=h1) and f['cells']:
                c = np.array([cell[:3] for cell in f['cells']], float)
                x, y = pr.transform(c[:, 0], c[:, 1]); col, row = ~tf * (np.asarray(x), np.asarray(y))
                row, col = np.floor(row).astype(int), np.floor(col).astype(int)
                ok = (row >= 0) & (row < shape[0]) & (col >= 0) & (col < shape[1])
                hot[row[ok], col[ok]] = True; np.add.at(frp, (row[ok], col[ok]), c[ok, 2]); n += int(ok.sum())
        return hot, frp, n
    for h in (3, 6, 24, 48):
        F[f'hot{h}_d'] = at(km(hot_grid(h, 0)[0]))
    hot12, frp12, n12 = hot_grid(12, 0); _, frp24, n_prev = hot_grid(24, 12); frp48 = hot_grid(48, 24)[1]
    dens = lambda g, m: np.log1p(gaussian_filter(g, m / res[0]) * 1e3)   # FRP density, Gaussian of sigma m metres
    g_s, g_l, g24 = dens(frp12, 500), dens(frp12, 1500), dens(frp24, 500)
    F['frp_s'] = g_s.ravel()[dom]; F['frp_l'] = g_l.ravel()[dom]
    F['frp_xs'] = dens(frp12, 250).ravel()[dom]; F['frp24_s'] = g24.ravel()[dom]; F['frp48_s'] = dens(frp48, 500).ravel()[dom]
    bins = np.zeros(shape, 'uint8'); k = 2 * int(round(750 / res[0])) + 1   # 6 h bins of the last 48 h with a detection within 750 m
    for b in range(8):
        hb = hot_grid(6 * (b + 1), 6 * b)[0]
        if hb.any():
            bins += maximum_filter(hb, size=k)
    F['bins48'] = bins.ravel()[dom]
    F['log_nhot12'] = np.full(n_dom, np.log1p(n12)); F['log_frp12'] = np.full(n_dom, np.log1p(float(frp12.sum())))
    F['hot_trend'] = np.full(n_dom, np.log1p(n12) - np.log1p(n_prev))
    # growth history: the ring before the recent one, local advance of the nearest perimeter point
    pobs = obs if fire != 'map20260802-66510' else json.loads((C.ROOT / 'data/perimeter_batch/map20260802-66510/associated-observed.json').read_text())   # as persist_size.recent_perims
    per = sorted(((C.utc(p['time']), p['geometry']) for p in pobs['perimeters']), key=lambda x: x[0])
    pre = [p for p in per if p[0] <= issue_t]
    assert all(p[0] <= issue_t for p in pre)
    e1 = [p for p in pre if p[0] <= pre[-1][0] - dt.timedelta(hours=18)] if pre else []
    e2 = [p for p in e1 if p[0] <= e1[-1][0] - dt.timedelta(hours=18)] if e1 else []
    dist_km = P['dist'].ravel()[dom] / 1000
    _, (ir, ic) = distance_transform_edt(~start, sampling=res, return_indices=True)   # nearest start cell of every cell
    nr, nc = ir.ravel()[dom], ic.ravel()[dom]
    h12 = km(hot12)
    F['seg_frp_s'] = g_s[nr, nc]; F['seg_frp_l'] = g_l[nr, nc]; F['seg_frp24_s'] = g24[nr, nc]; F['seg_bins48'] = bins[nr, nc]
    F['seg_hot_d'] = np.full(n_dom, np.nan, 'float32') if h12 is None else h12[nr, nc]
    rate = meta['rate_cells_h']; rate2 = None
    F['grow2_d'] = F['adv12_km'] = F['dist_over_adv'] = np.full(n_dom, np.nan, 'float32')
    if e1:
        a0 = S.W.raster_of(e1[-1][1], shape, tf, crs); hours = (pre[-1][0] - e1[-1][0]).total_seconds() / 3600
        d0 = km(a0)
        if d0 is not None:
            adv = d0[nr, nc] * (C.H / hours)                  # km the nearest perimeter point moved, scaled to 12 h
            F['adv12_km'] = adv; F['dist_over_adv'] = dist_km / (adv + 0.05)
        if e2:
            a00 = S.W.raster_of(e2[-1][1], shape, tf, crs); g2 = a0 & ~a00
            rate2 = float((g2 & P['burnable']).sum()) / ((e1[-1][0] - e2[-1][0]).total_seconds() / 3600)
            F['grow2_d'] = at(km(g2))
    lr = lambda v: np.nan if v is None else np.log(v * P['cell'] + 1e-4)
    F['log_rate2'] = np.full(n_dom, lr(rate2)); F['accel'] = np.full(n_dom, lr(rate) - lr(rate2))
    perim_km = float((start & ~binary_erosion(start)).sum()) * res[0] / 1000
    even = np.nan if rate is None else ALPHA * rate * C.H * P['cell'] / max(perim_km, res[0] / 1000)   # km if growth spread evenly
    F['dist_over_even'] = dist_km / (even + 0.05); F['log_perim_km'] = np.full(n_dom, np.log(perim_km + 1e-3))
    # wind and moisture of the issue-time HRRR run (12 h mean), relative to the direction from the nearest perimeter point
    for k in EXTRA['wind']:
        F[k] = np.full(n_dom, np.nan, 'float32')
    if (wx / 'ws.tif').exists():
        rd = lambda n: rasterio.open(wx / f'{n}.tif').read().astype('float32')
        ws, wd, m1, m100 = rd('ws'), np.deg2rad(rd('wd')), rd('m1'), rd('m100')
        u, v = (-ws * np.sin(wd)).mean(0), (-ws * np.cos(wd)).mean(0)      # blowing toward (east, north); wd = from
        rr, cc = np.unravel_index(dom, shape)
        wr = np.minimum(rr * ws.shape[1] // shape[0], ws.shape[1] - 1); wc_ = np.minimum(cc * ws.shape[2] // shape[1], ws.shape[2] - 1)
        dx, dy = (cc - nc).astype('float32'), -(rr - nr).astype('float32'); nd = np.hypot(dx, dy); nd[nd == 0] = 1
        uu, vv = u[wr, wc_], v[wr, wc_]; sp = np.hypot(uu, vv)
        F['wind_cos'] = (dx * uu + dy * vv) / (nd * np.maximum(sp, 1e-3)); F['wind_align'] = F['wind_cos'] * sp
        F['ws_mean'] = ws.mean(0)[wr, wc_]; F['ws_max'] = ws.max(0)[wr, wc_]; F['m1_mean'] = m1.mean(0)[wr, wc_]; F['m100'] = m100.mean(0)[wr, wc_]
    # terrain relative to the nearest perimeter point, fuel continuity
    with rasterio.open(S.W.landscape_path(fire)) as src:
        dem = src.read(1).astype('float32')
    F['dz_m'] = dem.ravel()[dom] - dem[nr, nc]; F['grade'] = F['dz_m'] / (dist_km * 1000 + res[0])
    F['burn_frac'] = uniform_filter(P['burnable'].astype('float32'), 17).ravel()[dom]
    return meta, X, dom, shape, np.column_stack([np.asarray(F[n], 'float32') for n in ENAMES])


def feats_issue(issue):
    S.set_issue(issue); C.wc.ws.ISSUE, C.wc.ws.DAY, C.wc.ws.MULTI = S.W.ISSUE, S.W.DAY, S.W.MULTI
    d = issue[:10].replace('-', ''); (FEAT2 / d).mkdir(parents=True, exist_ok=True); n = 0
    for fire, base in S.fires_for(issue):
        src, out = C.FEAT / d / f'{fire}.npz', FEAT2 / d / f'{fire}.npz'
        if out.exists() or not src.exists():
            continue
        try:
            meta, X, dom, shape, E = extra(fire, base, issue)
        except Exception as e:
            log.warning('%s %s failed: %r', d, fire, e); continue
        ref = np.load(src)['X']   # the extra columns must sit on exactly cell_rank's rows
        assert ref.shape == X.shape and np.allclose(ref, X, equal_nan=True), f'{fire}: rows differ from cell_rank features'
        np.savez_compressed(out, E=E, dom=dom.astype('int32'), shape=np.array(shape)); n += 1
    return issue, n


def cmd_feats():
    from multiprocessing import Pool
    with Pool(8) as p:
        for issue, n in p.imap_unordered(feats_issue, DAYS):
            log.info('%s: %d fire-days written', issue[:10], n)


def load_ext(fds):
    """(fire-days that have extra features, their extended matrices [X | E], (dom, shape) per fire-day)."""
    keep, XE, G = [], [], []
    for fd in fds:
        m = fd['meta']; f = FEAT2 / m['issue'].replace('-', '') / f"{m['fire']}.npz"
        if not f.exists():
            continue
        z = np.load(f)
        assert len(z['E']) == len(fd['X']) == len(z['dom']) and z['E'].shape[1] == len(ENAMES)
        keep.append(fd); XE.append(np.hstack([fd['X'], z['E']])); G.append((z['dom'], tuple(int(v) for v in z['shape'])))
    return keep, XE, G


def smooth(s, dom, shape, sigma):
    """Gaussian mean of the score over domain cells only (sigma in cells of 37.5 m)."""
    from scipy.ndimage import gaussian_filter
    g = np.zeros(shape, 'float32'); w = np.zeros(shape, 'float32')
    g.flat[dom] = s; w.flat[dom] = 1
    return (gaussian_filter(g, sigma) / np.maximum(gaussian_filter(w, sigma), 1e-6)).flat[dom]


def cols_for(groups):
    return list(range(len(C.FEATS))) + [len(C.FEATS) + ENAMES.index(n) for g in groups for n in EXTRA[g]]


def cmd_cv():
    all_fds = C.load_all(DAYS); fds, XE, G = load_ext(all_fds); fold = A.folds_for(all_fds)   # same folds as anatomy
    log.info('%d of %d fire-days have extra features', len(fds), len(all_fds))
    T = [f'# Extra cell features and score smoothing, Aug 2-30, out of fold by fire (development; n = {len(fds)} fire-days)', '',
         'Groups: ' + '; '.join(f'{g} = {", ".join(n)}' for g, n in EXTRA.items()), ''] + HEAD
    S_ = {}
    def run(name, groups):
        f = OUT / 'oof' / f'{name}.npy'; f.parent.mkdir(exist_ok=True)   # kept, so an interrupted cv resumes; delete after changing features
        if f.exists():
            v = np.load(f); assert len(v) == sum(len(fd['X']) for fd in fds)
            S_[name] = np.split(v, np.cumsum([len(fd['X']) for fd in fds])[:-1])
        else:
            S_[name] = oof(fds, fold, X=XE, cols=cols_for(groups))
            tmp = f.with_suffix('.tmp.npy'); np.save(tmp, np.concatenate(S_[name])); tmp.rename(f)
        r = score_rows(fds, S_[name])
        T.append(line(name, r, R.get('base'))); log.info(T[-1]); R[name] = r
        (OUT / 'cv.md').write_text('\n'.join(T) + '\n')
    R = {}
    run('base', [])
    for g in EXTRA:
        run(f'+{g}', [g])
    run('+hot+grow', ['hot', 'grow'])
    run('+all', list(EXTRA))
    for name in ('base', '+all'):
        for sg in (2, 5, 10):
            r = score_rows(fds, [smooth(s, d, sh, sg) for s, (d, sh) in zip(S_[name], G)])
            T.append(line(f'{name}, smoothed sigma {sg * 37.5:.0f} m', r, R['base'])); log.info(T[-1]); R[f'{name} s{sg}'] = r
    np.savez_compressed(OUT / 'oof_scores.npz', **{k.replace('+', 'p'): np.concatenate(v) for k, v in S_.items()},
                        n=np.array([len(fd['X']) for fd in fds]), fire=np.array([fd['meta']['fire'] for fd in fds]))
    m = train(fds, XE); names = C.FEATS + ENAMES; g = m.feature_importance('gain'); g = g / g.sum()
    T += ['', '## Gain importance, all features, fit on all fire-days', '', ', '.join(f'{names[i]} {g[i]:.3f}' for i in np.argsort(-g))]
    (OUT / 'cv.md').write_text('\n'.join(T) + '\n'); log.info('\n' + '\n'.join(T))


AREA_X = ['log_nhot12', 'log_frp12', 'hot_trend', 'log_rate2', 'accel', 'log_perim_km', 'ws_mean', 'ws_max', 'm1_mean', 'm100', 'log_hot24_1km', 'share_hot24_1km']


def cmd_area(cell='pall'):
    """growth area per fire-day, out of fold: entry 47's ridge features vs those plus fire-day activity / weather scalars (ridge, small GBM),
    each also blended with persistence as in entry 48 (geo). Cell order: the saved out-of-fold scores `cell` of cmd_cv."""
    import lightgbm as lgb
    all_fds = C.load_all(DAYS); fds, XE, _ = load_ext(all_fds); fold = A.folds_for(all_fds)
    z = np.load(OUT / 'oof_scores.npz'); assert list(z['fire']) == [fd['meta']['fire'] for fd in fds]
    scores = np.split(z[cell], np.cumsum(z['n'])[:-1])
    M = [fd['meta'] for fd in fds]; grp = np.array([fold[m['group']] for m in M]); y = np.array([A.target(m, 'abs') for m in M])
    caps = [len(fd['y_dom']) + len(fd['y_rest']) for fd in fds]

    def more(i):
        e = XE[i][:, len(C.FEATS):]; g = lambda n: e[:, ENAMES.index(n)]
        h24 = np.nan_to_num(g('hot24_d'), nan=1e9) <= 1.0
        mean = lambda v: float(np.nanmean(v)) if np.isfinite(v).any() else np.nan
        return [g(n)[0] for n in AREA_X[:6]] + [mean(g(n)) for n in AREA_X[6:10]] + [np.log(h24.sum() + 1), h24.mean()]
    F0 = np.array([A.area_feats(fd, p) for fd, p in zip(fds, scores)]); F1 = np.hstack([F0, np.array([more(i) for i in range(len(fds))])])

    def ridge(F):
        pr = np.zeros(len(y))
        for k in range(5):
            pr[grp == k] = A.ridge_pred(A.ridge_fit(F[grp != k], y[grp != k]), F[grp == k])
        return pr

    def gbm(F, q=None):
        pr = np.zeros(len(y)); par = dict(objective='quantile' if q else 'regression', alpha=q or .5, learning_rate=.05, num_leaves=7, min_data_in_leaf=20,
                                          feature_fraction=.8, lambda_l2=1.0, verbose=-1, num_threads=4, seed=0, deterministic=True, force_row_wise=True)
        for k in range(5):
            pr[grp == k] = lgb.train(par, lgb.Dataset(F[grp != k], y[grp != k]), 200).predict(F[grp == k])
        return pr
    n_of = lambda pr: [A.to_n(p, m, 'abs', c) for p, m, c in zip(pr, M, caps)]
    per = [A.persist_n(m, ALPHA) for m in M]; geo = lambda la: [max(1, round((a * b) ** .5)) for a, b in zip(la, per)]
    pred = {'ridge47': ridge(F0), 'ridge+': ridge(F1), 'gbm47': gbm(F0), 'gbm+': gbm(F1)}
    ns = {'persist': per, 'oracle': [m['n_obs'] for m in M]}
    for k, v in pred.items():
        ns[k] = n_of(v); ns[f'geo {k}'] = geo(ns[k])
    d = A.arms(fds, scores, ns); base = d['geo ridge47_iou']
    L = [f'# Growth area, Aug 2-30, out of fold by fire (development; n = {len(fds)}); cell order = OOF scores "{cell}"', '',
         'ridge47 = entry 47 features; + adds ' + ', '.join(AREA_X) + '. geo = sqrt(persistence x learned), entry 48. Diff vs geo ridge47 (the current rule), paired bootstrap.', '',
         '| area | mean IoU | pooled IoU | area ratio pooled | log-RMSE | diff vs geo ridge47 (better/worse) |', '|---|---|---|---|---|---|']
    for a in ns:
        h, n = d[f'{a}_hits'].sum(), d[f'{a}_n'].sum(); b = S.boot(d[f'{a}_iou'], base)
        rm = f"{np.sqrt(np.mean((np.log(np.array(ns[a]) + 1) - y) ** 2)):.3f}"
        L.append(f'| {a} | {d[f"{a}_iou"].mean():.3f} | {h / (n + d.n_obs.sum() - h):.3f} | {n / d.n_obs.sum():.2f} | {rm} | {b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}] {b[3]}/{b[4]} |')
    # upper quantile as a worst-case size: capture and area against the entry-50 style multiple of geo
    L += ['', '## Worst-case size from a learned upper quantile (pooled capture, area / observed growth, share of fire-days >= 80% captured)', '',
          '| rule | pooled capture | area / observed | fire-days >= 80% |', '|---|---|---|---|']
    def wc_row(name, nn):
        dd = A.arms(fds, scores, {'w': nn}); cap = dd.w_hits / dd.n_obs
        return f'| {name} | {dd.w_hits.sum() / dd.n_obs.sum():.3f} | {dd.w_n.sum() / dd.n_obs.sum():.1f} | {(cap >= .8).mean():.3f} |'
    L.append(wc_row('8.838 x geo ridge47 (entry 50 rule, area model OOF here)', [round(8.838 * v) for v in ns['geo ridge47']]))
    for q in (.9, .95, .975):
        L.append(wc_row(f'GBM quantile {q} on + features', n_of(gbm(F1, q))))
    (OUT / f'area_{cell}.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'screen2.log')], force=True)
    {'anatomy': cmd_anatomy, 'feats': cmd_feats, 'cv': cmd_cv, 'area': cmd_area}[sys.argv[1]](*sys.argv[2:])
