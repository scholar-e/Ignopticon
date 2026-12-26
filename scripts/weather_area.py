#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Forecast weather as input to HOW MUCH a fire grows (area and worst case), and the basic wind-ellipse prediction as a yardstick.
Development only (Aug 2-30, all days used before). No new ELMFIRE runs.

  download    HRRR 12Z runs f00-f12: the 10 m wind / 2 m T, RH where missing (data/raw/hrrr_hourly) and gust, rain, mixing height, CAPE,
              850/700 mb T and dew point (data/raw/hrrr_fire). Aug 1 too, for the day-before comparison.
  feats       one row of weather per fire-day -> data/screen2/weather.csv. Only the run issued at the issue time, and the previous day's
              run for "drier / windier than yesterday": both known at the issue.
  test [CELL] growth area and worst case with and without the weather; CELL = saved out-of-fold cell scores (screen2.py cv). Fires on
              one day share weather, so the training rows exclude the held-out DAY as well as the held-out fires; CIs resample days.
  baseline    where-to-burn skill at equal area: even buffer, wind ellipse, ELMFIRE order, learned order."""
import concurrent.futures as cf, csv, datetime as dt, json, logging, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
RAW, RAWF, OUT = ROOT / 'data/raw/hrrr_hourly', ROOT / 'data/raw/hrrr_fire', ROOT / 'data/screen2'
FIRE_FIELDS = ['GUST:surface', 'APCP:surface', 'HPBL:surface', 'CAPE:surface', 'TMP:850 mb', 'DPT:850 mb', 'TMP:700 mb']
TIMING = ['ws_max', 'ws_top3', 'ws_mean', 'ws_late', 'wind_shift', 'vpd_max', 'rh_min', 'dry_hours', 'hdw_max', 'd_ws', 'd_vpd', 'd_hdw']
UPPER = ['gust_max', 'gust_factor', 'rain_mm', 'hpbl_max', 'cape_max', 'c_haines', 'vent_max']
log = logging.getLogger('weather_area')


def fetch_fire(day, h):
    import hrrr_weather as W
    path = RAWF / f'hrrr_{day}_t12z_f{h:02d}.grb2'
    if path.exists():
        return
    url = f'{W.BUCKET}/hrrr.{day}/conus/hrrr.t12z.wrfsfcf{h:02d}.grib2'
    lines = W.get(url + '.idx').decode().splitlines(); parts = []
    for i, l in enumerate(lines):
        f = l.split(':')
        if ':'.join(f[3:5]) not in FIRE_FIELDS or (f[3] == 'APCP' and f[5] != f'{h - 1}-{h} hour acc fcst'):
            continue   # rain: the last hour's, not the running total
        parts.append(W.get(url, {'Range': f"bytes={f[1]}-{int(lines[i + 1].split(':')[1]) - 1 if i + 1 < len(lines) else ''}"}))
    want = len(FIRE_FIELDS) - (h == 0)
    if len(parts) != want:
        raise RuntimeError(f'{url}: {len(parts)} of {want} fields')
    tmp = path.with_suffix('.part'); tmp.write_bytes(b''.join(parts)); tmp.rename(path)


def cmd_download():
    import hrrr_weather as W
    RAWF.mkdir(parents=True, exist_ok=True); jobs = []
    with cf.ThreadPoolExecutor(12) as ex:
        for d in range(1, 31):
            for h in range(13):
                jobs.append(ex.submit(W.download, dt.datetime(2026, 8, d, 12), h, str(RAW)))
                if d > 1:
                    jobs.append(ex.submit(fetch_fire, f'202608{d:02d}', h))
        for j in cf.as_completed(jobs):
            j.result()
    log.info('%d files checked', len(jobs))


def series(day, boxes, upper):
    """{fire: (hours, fields) array} of the 3 km cells over each fire's box: the mean, except the max for gust. 'ws' is the mean of the cells'
    speeds (as in ws.tif; the mean vector reads low in terrain); the mean 10u/10v (grid-relative) are only for turning angles."""
    import pygrib
    from pyproj import CRS, Transformer
    names = ['10u', '10v', 'ws', '2t', '2r'] + (['gust', 'tp', 'blh', 'cape', 't850', 'dpt850', 't700'] if upper else [])
    out = {f: np.full((13, len(names)), np.nan) for f in boxes}; cells = None
    for h in range(13):
        uv = {}
        for path in [RAW / f'hrrr_{day}_t12z_f{h:02d}.grb2'] + ([RAWF / f'hrrr_{day}_t12z_f{h:02d}.grb2'] if upper else []):
            with pygrib.open(str(path)) as g:
                for m in g:
                    if cells is None:   # Lambert grid: index box of every fire once
                        t = Transformer.from_crs('EPSG:4326', CRS(m.projparams), always_xy=True)
                        x0, y0 = t.transform(m['longitudeOfFirstGridPointInDegrees'], m['latitudeOfFirstGridPointInDegrees'])
                        cells = {}
                        for f, (w, s, e, n) in boxes.items():
                            x, y = t.transform([w, w, e, e], [s, n, s, n])
                            i = np.rint((np.array(x) - x0) / m['DxInMetres']).astype(int); j = np.rint((np.array(y) - y0) / m['DyInMetres']).astype(int)
                            cells[f] = (slice(j.min(), j.max() + 1), slice(i.min(), i.max() + 1))
                            la, lo = m.latlons(); jm, im = (j.min() + j.max()) // 2, (i.min() + i.max()) // 2
                            assert abs(la[jm, im] - (s + n) / 2) < .1 and abs((lo[jm, im] + 180) % 360 - 180 - (w + e) / 2) < .1, f
                    k = {'gust': 'gust', 'tp': 'tp', 'blh': 'blh', 'hpbl': 'blh', 'cape': 'cape', 't': f't{m.level}', 'dpt': f'dpt{m.level}'}.get(m.shortName, m.shortName)
                    assert k in names, (m.shortName, m.level)
                    v = m.values
                    for f, c in cells.items():
                        out[f][h, names.index(k)] = v[c].max() if k == 'gust' else v[c].mean()
                    if k in ('10u', '10v'):
                        uv[k] = v
                        if len(uv) == 2:
                            sp = np.hypot(uv['10u'], uv['10v'])
                            for f, c in cells.items():
                                out[f][h, names.index('ws')] = sp[c].mean()
    return names, out


def summary(names, a, upper):
    g = lambda n: a[:, names.index(n)]
    u, v, T, rh, ws = g('10u'), g('10v'), g('2t') - 273.15, g('2r'), g('ws')
    vpd = 6.112 * np.exp(17.67 * T / (T + 243.5)) * (1 - rh / 100); hdw = ws * vpd
    # largest turn between 3 h mean winds, scaled by the weaker of the two (a turn in light wind counts little)
    m = [(u[i:i + 3].mean(), v[i:i + 3].mean()) for i in range(0, 11)]
    turn = max(np.arccos(np.clip(np.dot(p, q) / max(np.hypot(*p) * np.hypot(*q), 1e-6), -1, 1)) * min(np.hypot(*p), np.hypot(*q)) for i, p in enumerate(m) for q in m[i + 3:])
    r = dict(ws_max=ws.max(), ws_top3=np.sort(ws)[-3:].mean(), ws_mean=ws.mean(), ws_late=ws[7:].mean() - ws[:6].mean(), wind_shift=turn, vpd_max=vpd.max(),
             rh_min=rh.min(), dry_hours=int((rh < 25).sum()), hdw_max=hdw.max())
    if upper:
        t85, d85, t70 = g('t850') - 273.15, g('dpt850') - 273.15, g('t700') - 273.15
        cb = np.minimum(t85 - d85, 30) / 3 - 1; cb = np.where(cb > 5, 5 + (cb - 5) / 2, cb)       # continuous Haines, Mills & McCaw 2010
        r.update(gust_max=g('gust').max(), gust_factor=g('gust').max() / max(ws.max(), .5), rain_mm=np.nansum(g('tp')), hpbl_max=g('blh').max(), cape_max=g('cape').max(),
                 c_haines=((t85 - t70) / 2 - 2 + cb).max(), vent_max=(g('blh') * ws).max())
    return r


def check_summary():
    """constant wind, T and RH: no shift, no trend, the speed comes back."""
    names = ['10u', '10v', 'ws', '2t', '2r', 'gust', 'tp', 'blh', 'cape', 't850', 'dpt850', 't700']
    a = np.tile([3., 4., 5., 300., 20., 8., np.nan, 1000., 0., 290., 280., 280.], (13, 1)); a[1:, 6] = .5
    r = summary(names, a, True)
    assert r['wind_shift'] < 1e-6 and abs(r['ws_late']) < 1e-9 and abs(r['ws_max'] - 5) < 1e-9 and r['dry_hours'] == 13 and r['rain_mm'] == 6 and r['gust_factor'] == 1.6, r
    a[7:, :2] = [-4., 3.]   # 90 degree turn at the same speed
    assert abs(summary(names, a, True)['wind_shift'] - 5 * np.pi / 2) < 1e-6


def fire_boxes(day):
    """bbox of each fire's latest FEDS perimeter at or before the issue."""
    import cell_rank as C
    from shapely.geometry import shape
    issue = f'2026-08-{day[6:]}T12:00'; C.S.set_issue(issue); out = {}
    for f in sorted((C.FEAT / day).glob('*.npz')):
        p = C.S.W.fire_inputs(f.stem)[1] if f.stem != 'map20260802-66510' else ROOT / 'data/perimeter_batch/map20260802-66510/associated-observed.json'
        pre = [q for q in json.loads(Path(p).read_text())['perimeters'] if C.utc(q['time']) <= C.utc(issue)]
        out[f.stem] = shape(max(pre, key=lambda q: C.utc(q['time']))['geometry']).bounds
    return out


def feats_day(d):
    day, prev = f'202608{d:02d}', f'202608{d - 1:02d}'; box = fire_boxes(day)
    n, a = series(day, box, True); np_, b = series(prev, box, False); rows = []
    for f in box:
        r, y = summary(n, a[f], True), summary(np_, b[f], False)
        r.update(d_ws=r['ws_mean'] - y['ws_mean'], d_vpd=r['vpd_max'] - y['vpd_max'], d_hdw=r['hdw_max'] - y['hdw_max'])
        rows.append(dict(fire=f, **r))
    return rows


def cmd_feats():
    from multiprocessing import Pool
    check_summary()
    with Pool(4) as p:
        d = pd.DataFrame([r for rows in p.imap(feats_day, range(2, 31), chunksize=1) for r in rows])
    assert d.fire.is_unique and not d[TIMING + UPPER].isna().any().any(), d.isna().sum().to_dict()
    d.to_csv(OUT / 'weather.csv', index=False, float_format='%.4g'); log.info('%d fire-days\n%s', len(d), d[TIMING + UPPER].describe().T[['min', '50%', 'max']].round(2))


def boot_days(diff, days, B=10000):
    """mean difference with a 95% interval from resampling whole days."""
    u, ix = np.unique(days, return_inverse=True); s, n = np.bincount(ix, diff), np.bincount(ix)
    k = np.random.default_rng(0).integers(0, len(u), (B, len(u))); m = s[k].sum(1) / n[k].sum(1)
    return f'{np.mean(diff):+.3f} [{np.percentile(m, 2.5):+.3f}, {np.percentile(m, 97.5):+.3f}] {(diff > 0).sum()}/{(diff < 0).sum()}'


def cmd_test(cell='pall'):
    import screen2 as Z, lightgbm as lgb
    C, A = Z.C, Z.A; fds, _, _ = Z.load_ext(C.load_all(Z.DAYS)); z = np.load(OUT / 'oof_scores.npz')
    assert list(z['fire']) == [fd['meta']['fire'] for fd in fds]
    scores = np.split(z[cell], np.cumsum(z['n'])[:-1]); M = [fd['meta'] for fd in fds]
    w = pd.read_csv(OUT / 'weather.csv').set_index('fire').loc[[m['fire'] for m in M]]
    F0 = np.array([A.area_feats(fd, p) for fd, p in zip(fds, scores)]); y = np.array([A.target(m, 'abs') for m in M])
    day, grp = np.array([m['issue'] for m in M]), np.array([m['group'] for m in M]); caps = [len(fd['y_dom']) + len(fd['y_rest']) for fd in fds]
    sets = {'now': F0, '+timing': np.hstack([F0, w[TIMING]]), '+upper air, gust, rain': np.hstack([F0, w[UPPER]]), '+both': np.hstack([F0, w[TIMING + UPPER]])}
    par = dict(learning_rate=.05, num_leaves=7, min_data_in_leaf=20, feature_fraction=.8, lambda_l2=1.0, verbose=-1, num_threads=4, seed=0, deterministic=True, force_row_wise=True)

    def held_out(F, fit):
        pr = np.zeros(len(y))
        for d in np.unique(day):
            te = day == d; tr = ~te & ~np.isin(grp, grp[te])   # neither that day nor its fires
            pr[te] = fit(F[tr], y[tr], F[te])
        return pr
    ridge = lambda X, t, Q: A.ridge_pred(A.ridge_fit(X, t), Q)
    gbm = lambda q=None: lambda X, t, Q: lgb.train(dict(par, objective='quantile' if q else 'regression', alpha=q or .5), lgb.Dataset(X, t), 200).predict(Q)
    n_of = lambda pr: [A.to_n(p, m, 'abs', c) for p, m, c in zip(pr, M, caps)]
    per = [A.persist_n(m, Z.ALPHA) for m in M]; geo = lambda la: [max(1, round((a * b) ** .5)) for a, b in zip(la, per)]
    pred = {f'{k}, {mn}': held_out(F, fit) for k, F in sets.items() for mn, fit in (('ridge', ridge), ('trees', gbm()))}
    ns = {k: geo(n_of(v)) for k, v in pred.items()}; ns['perfect area'] = [m['n_obs'] for m in M]
    d = A.arms(fds, scores, ns); ob = d.n_obs.values; base = d['now, ridge_iou'].values
    L = [f'# Forecast weather for growth area, Aug 2-30 (development; n = {len(fds)}; held out by day and fire; cell order "{cell}")', '',
         'timing = ' + ', '.join(TIMING) + '; upper = ' + ', '.join(UPPER) + '. Area = sqrt(persistence x learned) (entry 48). CIs resample days; better/worse in fire-days.', '',
         '| area model | log error of the learned part | mean IoU | pooled IoU | vs now, ridge |', '|---|---|---|---|---|']
    for k in ns:
        h, n = d[f'{k}_hits'].sum(), d[f'{k}_n'].sum(); e = f'{np.sqrt(np.mean((pred[k] - y) ** 2)):.3f}' if k in pred else ''
        L.append(f'| {k} | {e} | {d[f"{k}_iou"].mean():.3f} | {h / (n + ob.sum() - h):.3f} | {boot_days(d[f"{k}_iou"].values - base, day)} |')
    big = ob * np.array([m['cell'] for m in M]); big = big >= np.quantile(big, .9)
    L += ['', '## Worst case: capture at the same total area', '', 'Each rule is scaled so its total marked area equals 10x the observed growth; capture is then comparable.', '',
          '| rule | pooled capture | biggest 10% of fire-days | fire-days >= 80% captured |', '|---|---|---|---|']
    rules = {'current (multiple of the area)': ns['now, ridge']}
    for k, F in sets.items():
        rules[f'90% quantile trees, {k}'] = np.exp(held_out(F, gbm(.9)))
    for k, n in rules.items():
        n, lo, hi = np.asarray(n, float), 0., 1e3
        for _ in range(40):
            mid = (lo + hi) / 2; lo, hi = (mid, hi) if np.minimum(n * mid, caps).sum() < 10 * ob.sum() else (lo, mid)
        x = A.arms(fds, scores, {'w': [max(1, int(round(v))) for v in np.minimum(n * lo, caps)]}).w_hits.values
        L.append(f'| {k} | {x.sum() / ob.sum():.3f} | {x[big].sum() / ob[big].sum():.3f} | {(x / ob >= .8).mean():.3f} |')
    (OUT / f'weather_area_{cell}.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


def cmd_baseline(cell='base'):
    import screen2 as Z
    C = Z.C; fds, XE, _ = Z.load_ext(C.load_all(Z.DAYS)); names = C.FEATS + Z.ENAMES; col = lambda X, n: X[:, names.index(n)]
    v = np.load(OUT / 'oof' / f'{cell}.npy'); assert len(v) == sum(len(f['X']) for f in fds); s = np.split(v, np.cumsum([len(f['X']) for f in fds])[:-1]); R = []
    for fd, X, p in zip(fds, XE, s):
        m = fd['meta']; n = m['n_obs']; d = col(X, 'dist_km'); mph = np.nanmean(col(X, 'ws_mean'))
        LB, e = ellipse_shape(mph); iou = lambda key: Z.iou(C.hits_at(fd, np.argsort(key, kind='stable'), n), n, n)
        R.append(dict(day=m['issue'], buffer=iou(d), ellipse=iou(d * (1 - e * np.nan_to_num(col(X, 'wind_cos')))), elmfire=iou(np.arange(len(d))), learned=iou(-p)))
    r = pd.DataFrame(R); L = [f'# Basic predictions vs ours, Aug 2-30: which ground burns, everyone marking the same area (n = {len(r)}; learned = out of fold "{cell}")', '',
                              '| prediction | mean IoU | learned minus this (days resampled; better/worse) |', '|---|---|---|']
    for k, lab in [('buffer', 'even ring around the fire'), ('ellipse', 'wind ellipse (basic)'), ('elmfire', 'ELMFIRE ensemble order'), ('learned', 'learned order')]:
        L.append(f'| {lab} | {r[k].mean():.3f} | {boot_days((r.learned - r[k]).values, r.day.values) if k != "learned" else ""} |')
    (OUT / f'baseline_{cell}.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


def ellipse_shape(mph):
    """length-to-breadth and eccentricity of where_skill.py's wind ellipse; no wind data -> a circle (the even ring)."""
    import screen2 as Z
    LB = Z.C.S.W.length_to_breadth(float(np.nan_to_num(mph)) * 1.609)
    return LB, (1 - 1 / LB ** 2) ** .5


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s', handlers=[logging.StreamHandler(sys.stdout)], force=True)
    {'download': cmd_download, 'feats': cmd_feats, 'test': cmd_test, 'baseline': cmd_baseline}[sys.argv[1]](*sys.argv[2:])
