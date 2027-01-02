#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "shapely>=2.1", "netCDF4", "lightgbm"]
# ///
"""Will a fire grow in the next 12 h at all? Stop (fires with fresh heat) and wake-up (fires without), MODELLING_LOG entry 67.

The 2026 NRT feed repeats the last heat time in `t` for quiet fires; the real time is in primarykey.
Rows: with heat in the last 5 days (FEDS closes a fire after that, so none grows), every uncontained, WFIGS-matched 12Z FEDS fire-day with an outline 18-72 h earlier and one at +12 h, May-Nov; growing or not.
  fetch     -> data/stop_wake/rows.csv (2018-2021 and 2026)
  dev       2018-2021 only, leave one year out -> dev.md, oof.csv
  freeze    train on 2018-2021 -> model_{active,still}.txt, rule.json
  test      once on 2026 -> test.md
  check     self-checks"""
import collections, datetime as dt, functools, hashlib, json, logging, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import past_weather as W

OUT = W.ROOT / 'data/stop_wake'
H, LAGS = W.H, (12, 24, 48, 96)
PROPS = ('n_newpixels', 'meanfrp', 'flinelen', 'n_pixels', 'fperim')
DEV = (2018, 2019, 2020, 2021)
HIST = ['log_size', 'age', 'doy', *(f'grow{h}' for h in LAGS), 'since_grow', 'n_grow96']
HEAT = [*(f'new{h}' for h in LAGS), 'frp0', 'frp12', 'line0', 'line12', 'since_heat', 'log_pix', 'log_perim']
YDAY = [v + '_1' for v in W.VARS if v != 'th'] + ['hdw_1']
TODAY = ['vs', 'vpd', 'erc', 'fm100', 'pr', 'hdw', 'd_vs', 'd_vpd', 'd_hdw', 'turn']
ARMS = {'history': HIST, 'history + heat': HIST + HEAT, '+ weather of the day before': HIST + HEAT + YDAY, '+ weather of the day itself': HIST + HEAT + YDAY + TODAY}
PAR = dict(objective='binary', learning_rate=.05, num_leaves=15, min_data_in_leaf=50, lambda_l2=1., verbose=-1, num_threads=8, seed=0, deterministic=True,
           force_row_wise=True)
log = logging.getLogger('stop_wake')


def features(t, ts, s):
    """only outlines at or before t. s[u] = (km2, box, newpixels, frp, line, pixels, perimeter); ts sorted."""
    past = [u for u in ts if u <= t]; area = [s[u][0] for u in past]
    at = lambda u: next((v for v in reversed(past) if v <= u), None)
    f = dict(log_size=np.log(s[t][0]), age=(t - ts[0]).total_seconds() / 86400, doy=t.timetuple().tm_yday)
    for h in LAGS:
        o = at(t - H(h)); f[f'grow{h}'] = np.log(max(s[t][0] - (s[o][0] if o else 0), 0) + 1e-3)   # km2 added since; a younger fire: all of it
        f[f'new{h}'] = np.log1p(sum(s[u][2] for u in past if u > t - H(h)))
    hours = lambda q: (t - q[-1]).total_seconds() / 3600 if q else np.nan
    g = [b for a, b, x, y in zip(past, past[1:], area, area[1:]) if y > x + .01]
    f.update(since_grow=hours(g), n_grow96=sum(u > t - H(96) for u in g), since_heat=hours([u for u in past if s[u][2] > 0]))
    for h in (0, 12):
        v = s.get(t - H(h)); f[f'frp{h}'], f[f'line{h}'] = (v[3] * v[2], v[4]) if v else (np.nan, np.nan)   # mean FRP x pixels = total
    f.update(log_pix=np.log1p(s[t][5]), log_perim=np.log(s[t][6] + 1e-3))
    return f


def cmd_fetch():
    years = (*DEV, 2026); get = functools.partial(W.month, extra=(*PROPS, 'primarykey'))
    with ThreadPoolExecutor(8) as p:
        P = [r for q in p.map(get, [(y, m) for y in years for m in range(5, 12)]) for r in q]; I = dict(p.map(W.incidents, years))
    S = collections.defaultdict(dict); rows, n = [], collections.Counter()
    for y, f, t, a, w, so, e, no, *x, key in P:
        t = dt.datetime.fromisoformat(key.split('|')[2][:19]) if key else t
        assert t not in S[y, f], (y, f, t)
        S[y, f][t] = (a, (w, so, e, no), *(v or 0 for v in x))
    for (y, f), s in S.items():
        ts = sorted(s)
        for t in ts:
            if t.hour != 12 or not any(H(18) <= t - u <= H(72) for u in ts):
                continue
            w, so, e, no = s[t][1]; inc = I[y]; ms = (t - dt.datetime(1970, 1, 1)).total_seconds() * 1000
            dx = np.maximum(np.maximum(w - inc[:, 0], inc[:, 0] - e), 0); dy = np.maximum(np.maximum(so - inc[:, 1], inc[:, 1] - no), 0)
            hit = inc[(np.hypot(dx, dy) <= .05) & (inc[:, 2] <= ms)]
            if not len(hit) or hit[0, 3] <= ms:
                continue
            if t + H(12) not in s:
                n[y, 'no +12 h outline'] += 1; continue
            x = features(t, ts, s)
            if not x['since_heat'] <= 120:
                n[y, 'no heat for 5 days'] += 1; continue
            rows.append(dict(year=y, fire=f'{y}-{f}', day=t.date().isoformat(), lat=(so + no) / 2, lon=(w + e) / 2, heat=s[t][2] > 0,
                             growth=s[t + H(12)][0] - s[t][0], **x))
    d = pd.DataFrame(rows)
    jobs = [(v, y, *(d.loc[d.year == y, c].values for c in ('doy', 'lat', 'lon'))) for v in W.VARS for y in years]
    with ProcessPoolExecutor(12) as p:
        for v, y, o in p.map(W.weather, jobs):
            d.loc[d.year == y, v] = o[0]; d.loc[d.year == y, v + '_1'] = o[1]
    d['hdw'], d['hdw_1'] = d.vs * d.vpd, d.vs_1 * d.vpd_1
    for v in ('vs', 'vpd', 'hdw'):
        d['d_' + v] = d[v] - d[v + '_1']
    d['turn'] = np.abs((d.th - d.th_1 + 180) % 360 - 180)
    d.to_csv(OUT / 'rows.csv', index=False)
    log.info('%s\n%s', dict(n), d.groupby(['year', 'heat']).agg(n=('fire', 'size'), fires=('fire', 'nunique'), last=('day', 'max'), grew=('growth', lambda v: (v > .01).mean()), no_wx=('vpd', lambda v: v.isna().sum())).to_string())


def auc(x, y, w):
    """weighted AUC, ties half. w: (rows,) or (rows, resamples)."""
    w = w.reshape(len(x), -1); u, ix = np.unique(x, return_inverse=True); o = np.argsort(ix, kind='stable'); cut = np.flatnonzero(np.diff(ix[o], prepend=-1))
    a, b = (np.add.reduceat((w * m[:, None])[o], cut) for m in (y, ~y))
    below = np.cumsum(b, 0) - b
    return (a * (below + b / 2)).sum(0) / (a.sum(0) * b.sum(0))


def resample(fire, B=1000):
    """weights of B draws of whole fires."""
    u, ix = np.unique(fire, return_inverse=True); rng = np.random.default_rng(0)
    return np.stack([np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[ix] for _ in range(B)], 1).astype('float32')


def line(name, x, y, w, W_, base=None):
    """AUC with 95% interval, minus the baseline score, and quiet days still flagged when 90% of the growing days are."""
    a, A = auc(x, y, w)[0], auc(x, y, W_); ci = lambda v: f'[{np.percentile(v, 2.5):+.3f}, {np.percentile(v, 97.5):+.3f}]'
    cut = np.quantile(x[y], .1); d = ''
    if base is not None:
        d = f'{a - auc(base, y, w)[0]:+.3f} {ci(A - auc(base, y, W_))}'
    return f'| {name} | {a:.3f} {ci(A)} | {d} | {(x[~y] >= cut).mean():.3f} |'


HEAD = ['| score | AUC | minus recent rate | quiet days flagged when 90% of growing ones are |', '|---|---|---|---|']
SETS = {'active': ('Stop: fires with fresh heat at the issue', lambda d: d.heat), 'still': ('Wake-up: no fresh heat, heat within 5 days', lambda d: ~d.heat)}


def table(d, scores):
    """scores: {name: array over d}. Recent rate = km2 added in the last 24 h (the rate of entry 66)."""
    y = (d.growth > .01).values; w, R = np.ones(len(d)), resample(d.fire.values); base = d.grow24.values
    return [f'{len(d)} fire-days, {d.fire.nunique()} fires, {y.mean():.1%} grew', '', *HEAD, line('recent rate', base, y, w, R)] + [
        line(k, v, y, w, R, base) for k, v in scores.items()]


def fit(d, cols):
    import lightgbm as lgb
    return lgb.train(PAR, lgb.Dataset(d[cols].values, (d.growth > .01).values.astype(int)), 200)


def cmd_dev():
    D = pd.read_csv(OUT / 'rows.csv'); D = D[D.year.isin(DEV)].reset_index(drop=True)
    L = ['# Will it grow in 12 h? 2018-2021, leave one year out (development)', '', 'Trees, separate models for the two groups; intervals resample fires.']
    for s, (title, pick) in SETS.items():
        d = D[pick(D)].reset_index(drop=True); S = {}
        for a, cols in ARMS.items():
            S[a] = np.zeros(len(d))
            for y in DEV:
                te = (d.year == y).values; S[a][te] = fit(d[~te], cols).predict(d.loc[te, cols].values)
        L += ['', f'## {title}', '', *table(d, S)]
        y, w, R = (d.growth > .01).values, np.ones(len(d)), resample(d.fire.values); k = list(S)
        L += [''] + [f'- {b} minus {a}: {auc(S[b], y, w)[0] - auc(S[a], y, w)[0]:+.4f} [{lo:+.4f}, {hi:+.4f}]' for a, b in zip(k, k[1:])
                     for lo, hi in [np.percentile(auc(S[b], y, R) - auc(S[a], y, R), [2.5, 97.5])]]
        L += ['', '| year | fire-days | recent rate | ' + ' | '.join(S) + ' |', '|---' * (len(S) + 3) + '|']
        L += [f'| {t} | {q.sum()} | ' + ' | '.join(f'{auc(v[q], y[q], w[q])[0]:.3f}' for v in (d.grow24.values, *S.values())) + ' |' for t in DEV for q in [(d.year == t).values]]
        o = d[['year', 'fire', 'day', 'growth', 'grow24']].assign(**{f'p_{i}': v for i, v in enumerate(S.values())}); o.to_csv(OUT / f'oof_{s}.csv', index=False)
    L += sim()
    (OUT / 'dev.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


def sim():
    """the same scores on the fire-days simulated for entries 64 and 66, against our forecast area."""
    o = pd.concat([pd.read_csv(OUT / f'oof_{s}.csv') for s in SETS])
    q = pd.read_csv(W.ROOT / 'data/quiet_test/rows.csv').merge(pd.read_csv(W.ROOT / 'data/quiet_test/sample.csv')[['id', 'day']]); q = q[q.outcome == 'done']
    g = pd.read_csv(W.ROOT / 'data/past_test/rows.csv'); pop = json.loads((W.ROOT / 'data/past_test/plan.json').read_text())['population_size']
    g = pd.DataFrame(dict(fire=[f'{y}-F{i % 1000000}' for y, i in zip(g.year, g.group)], day=g.issue, w=g.year.map(lambda y: pop[str(y)] / 40), ours=g.n_geo * g.km2 / g.n_obs))
    b = pd.concat([g.assign(grew=True), q[['fire', 'day', 'w', 'ours']].assign(grew=False)]); n = len(b)
    b['fire'] = b.fire.str.replace(r'-F0+', '-F', regex=True); o['fire'] = o.fire.str.replace(r'-F0+', '-F', regex=True); b = b.merge(o, on=['fire', 'day'])
    y, w, R = b.grew.values, b.w.values, resample(b.fire.values); R = R * w[:, None]
    L = ['', '## On the simulated fire-days of entries 64 and 66, weighted as there', '', f'{len(b)} of {n} matched.', '', '| score | AUC | minus our forecast area |', '|---|---|---|']
    for k, v in {'our forecast area': b.ours.values, 'history + heat': b.p_1.values, '+ weather of the day before': b.p_2.values}.items():
        e = auc(v, y, R) - auc(b.ours.values, y, R); L.append(f'| {k} | {auc(v, y, w)[0]:.3f} | {auc(v, y, w)[0] - auc(b.ours.values, y, w)[0]:+.3f} [{np.percentile(e, 2.5):+.3f}, {np.percentile(e, 97.5):+.3f}] |')
    return L


def cmd_freeze():
    if (OUT / 'rule.json').exists():
        sys.exit('rule.json exists: frozen')
    D = pd.read_csv(OUT / 'rows.csv'); D = D[D.year.isin(DEV)]; cols = ARMS['history + heat']; sha = {}
    for s, (_, pick) in SETS.items():
        f = OUT / f'model_{s}.txt'; fit(D[pick(D)], cols).save_model(str(f)); sha[s] = hashlib.sha256(f.read_bytes()).hexdigest()
    (OUT / 'rule.json').write_text(json.dumps(dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), arm='history + heat', columns=cols,
                                                   trained_on=list(DEV), sha256=sha), indent=1) + '\n')


def cmd_test():
    import lightgbm as lgb
    if (OUT / 'test.md').exists():
        sys.exit('test.md exists: tested once')
    rule = json.loads((OUT / 'rule.json').read_text()); D = pd.read_csv(OUT / 'rows.csv'); D = D[D.year == 2026]
    L = ['# Will it grow in 12 h? Frozen model (2018-2021) on 2026, tested once', '', 'Intervals resample fires.']
    for s, (title, pick) in SETS.items():
        f = OUT / f'model_{s}.txt'; assert hashlib.sha256(f.read_bytes()).hexdigest() == rule['sha256'][s]
        d = D[pick(D)].reset_index(drop=True); p = lgb.Booster(model_file=str(f)).predict(d[rule['columns']].values)
        d.assign(p=p)[['fire', 'day', 'growth', 'grow24', 'p']].to_csv(OUT / f'test_{s}.csv', index=False)
        L += ['', f'## {title}', '', *table(d, {'history + heat (frozen)': p}), '', '| forecast chance | fire-days | mean forecast | grew |', '|---|---|---|---|']
        b = pd.cut(p, [0, .1, .25, .5, .75, .9, 1]); L += [f'| {k} | {len(q)} | {q.p.mean():.2f} | {(q.growth > .01).mean():.2f} |' for k, q in d.assign(p=p).groupby(b, observed=True)]
    (OUT / 'test.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


def cmd_check():
    a = np.array; assert auc(a([3., 1, 2, 1]), a([True, True, False, False]), np.ones(4))[0] == 2.5 / 4
    t0 = dt.datetime(2020, 8, 1, 12); s = {t0 + H(12 * k): (1. + k, None, k, 2., .5, 3, 4.) for k in range(6)}; ts = sorted(s); t = ts[3]
    f = features(t, ts, s); g = features(t, ts[:4], {u: s[u] for u in ts[:4]}); assert f == g, 'features read the future'
    assert np.isclose(f['grow24'], np.log(2 + 1e-3)) and np.isclose(f['new24'], np.log1p(5)) and f['since_grow'] == f['since_heat'] == 0 and f['n_grow96'] == 3
    print('ok')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'stop_wake.log')])
    globals()['cmd_' + sys.argv[1]]()
