#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "shapely>=2.1", "netCDF4", "lightgbm"]
# ///
"""Does the weather that actually happened help predict how much a fire grows in 12 h? Upper bound for forecast weather (entry 62).

Rows: 12Z fire-days from FEDS large-fire outlines, May-Nov 2018-2021 (archive) and May-Aug 2026 (NRT, CONUS), with an outline at
+12 h, growth > 0.01 km2, an outline 18-72 h earlier, matched to a WFIGS incident (origin within 0.05 deg of the outline's box)
and uncontained at the issue. Target: log growth km2. Weather: gridMET of the same calendar day (observed, so a near-perfect
forecast) at the box centre, plus the change since the day before.
Fixed before any result: leave one year out; primary = log-RMSE pooled over the 5 years, trees, history + weather minus history,
95% interval resampling days. Control: the same weather with days shuffled within each year.

  past_weather.py fetch   -> data/past_weather/rows.csv        past_weather.py test    -> data/past_weather/results.md"""
import calendar, collections, datetime as dt, json, logging, sys, urllib.parse, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/past_weather'; OUT.mkdir(parents=True, exist_ok=True)
FEDS = 'https://openveda.cloud/api/features/collections/public.eis_fire_lf_perimeter_%s/items?'
WFIGS = 'https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Incident_Locations/FeatureServer/0/query?'
YEARS = [2018, 2019, 2020, 2021, 2026]
VARS = ['vs', 'vpd', 'erc', 'fm100', 'pr', 'th']
HIST = ['log_size', 'rate12', 'rate18', 'rate48', 'age', 'doy']
WX = ['vs', 'vpd', 'erc', 'fm100', 'pr', 'hdw', 'd_vs', 'd_vpd', 'd_hdw', 'turn']
log = logging.getLogger('past_weather')


def H(h):
    return dt.timedelta(hours=h)


def get(url):
    for k in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.load(r)
        except OSError:
            if k == 2:
                raise


def month(job, extra=()):
    """[(year, fire, time, km2, *box, *extra properties)] of one month."""
    y, m = job; col = 'nrt' if y == 2026 else 'archive'; out, off = [], 0
    while True:
        d = get(FEDS % col + urllib.parse.urlencode({
            'datetime': f'{y}-{m:02d}-01T00:00:00Z/{y}-{m:02d}-{calendar.monthrange(y, m)[1]}T23:59:59Z', 'limit': 2000, 'offset': off,
            'properties': ','.join(['fireid,t,farea,region', *extra]), 'bbox-only': 'true'}))
        f = d['features']; off += len(f)
        for x in f:
            p = x['properties']
            if p.get('region') in (None, 'CONUS') and x['geometry']:
                xy = np.array(x['geometry']['coordinates'][0])[:, :2]
                out.append((y, p['fireid'], dt.datetime.fromisoformat(p['t'][:19]), p['farea'], *xy.min(0), *xy.max(0), *(p.get(k) for k in extra)))
        if not f or off >= d['numberMatched']:
            return out


def incidents(y):
    out = []
    while True:
        f = get(WFIGS + urllib.parse.urlencode(dict(
            where=f"IncidentTypeCategory='WF' AND FireDiscoveryDateTime >= TIMESTAMP '{y}-01-01 00:00:00' AND "
                  f"FireDiscoveryDateTime < TIMESTAMP '{y + 1}-01-01 00:00:00' AND IncidentSize >= 10",
            outFields='IncidentSize,FireDiscoveryDateTime,ContainmentDateTime,ControlDateTime,FireOutDateTime', f='geojson',
            resultOffset=len(out), resultRecordCount=2000, orderByFields='IncidentSize DESC')))['features']
        out += f
        if len(f) < 2000:
            break
    inf = float('inf'); a = []
    for x in out:
        if x['geometry']:
            p = x['properties']; end = [p[k] for k in ('ContainmentDateTime', 'ControlDateTime', 'FireOutDateTime') if p[k]]
            a.append((*x['geometry']['coordinates'][:2], p['FireDiscoveryDateTime'], min(end) if end else inf))
    return y, np.array(a)   # largest first


def weather(job):
    """gridMET at (day of year, lat, lon) and the day before."""
    import netCDF4
    var, y, doy, lat, lon = job
    with netCDF4.Dataset(ROOT / f'data/raw/gridmet/{var}_{y}.nc') as d:
        la, lo = d['lat'][:], d['lon'][:]
        v = next(d[k] for k in d.variables if d[k].ndim == 3)
        i, j = np.abs(la[:, None] - lat).argmin(0), np.abs(lo[:, None] - lon).argmin(0)
        out = np.full((2, len(doy)), np.nan)
        for k in np.unique(np.concatenate([doy, doy - 1])):
            if 1 <= k <= v.shape[0]:
                g = np.ma.filled(v[k - 1].astype(float), np.nan)
                for s in (0, 1):
                    q = doy - s == k; out[s, q] = g[i[q], j[q]]
    return var, y, out


def cmd_fetch():
    jobs = [(y, m) for y in YEARS for m in range(5, 9 if y == 2026 else 12)]
    with ThreadPoolExecutor(8) as p:
        P = [r for rows in p.map(month, jobs) for r in rows]; I = dict(p.map(incidents, YEARS))
    log.info('%d outlines; incidents %s', len(P), {y: len(v) for y, v in I.items()})
    S = collections.defaultdict(dict)
    for y, f, t, a, *box in P:
        S[y, f][t] = (a, box)
    rows, n = [], collections.Counter()
    for (y, f), s in S.items():
        ts = sorted(s)
        for t in ts:
            if t.hour != 12 or t + H(12) not in s or s[t + H(12)][0] <= s[t][0] + .01:
                continue

            def rate(lo, hi):
                old = [u for u in ts if H(lo) <= t - u <= H(hi)]   # outlines before the issue only
                return np.log(max(s[t][0] - s[old[-1]][0], 0) / ((t - old[-1]).total_seconds() / 3600) + 1e-3) if old else np.nan
            if np.isnan(rate(18, 72)):
                continue
            w, so, e, no = s[t][1]; inc = I[y]; ms = (t - dt.datetime(1970, 1, 1)).total_seconds() * 1000
            dx = np.maximum(np.maximum(w - inc[:, 0], inc[:, 0] - e), 0); dy = np.maximum(np.maximum(so - inc[:, 1], inc[:, 1] - no), 0)
            hit = inc[(np.hypot(dx, dy) <= .05) & (inc[:, 2] <= ms)]
            why = 'no incident' if not len(hit) else 'contained' if hit[0, 3] <= ms else 'kept'; n[y, why] += 1
            if why == 'kept':
                rows.append(dict(year=y, fire=f'{y}-{f}', day=t.date().isoformat(), doy=t.timetuple().tm_yday, lat=(so + no) / 2, lon=(w + e) / 2,
                                 log_size=np.log(s[t][0]), rate12=rate(12, 72), rate18=rate(18, 72), rate48=rate(48, 96),
                                 age=(t - ts[0]).total_seconds() / 86400, y=np.log(s[t + H(12)][0] - s[t][0])))
    d = pd.DataFrame(rows); log.info('%s', dict(n))
    jobs = [(v, y, *(d.loc[d.year == y, c].values for c in ('doy', 'lat', 'lon'))) for v in VARS for y in YEARS]
    with ProcessPoolExecutor(6) as p:
        for v, y, o in p.map(weather, jobs):
            d.loc[d.year == y, v] = o[0]; d.loc[d.year == y, v + '_1'] = o[1]
    d['hdw'] = d.vs * d.vpd
    for v in ('vs', 'vpd'):
        d['d_' + v] = d[v] - d[v + '_1']
    d['d_hdw'] = d.hdw - d.vs_1 * d.vpd_1
    d['turn'] = np.abs((d.th - d.th_1 + 180) % 360 - 180)   # wind direction change since yesterday, degrees
    d.to_csv(OUT / 'rows.csv', index=False)
    log.info('%d rows, %d fires\n%s', len(d), d.fire.nunique(), d[WX].describe(percentiles=[.5]).round(2).to_string())


def ridge(a, b, q):
    mu, sd = np.nanmean(a, 0), np.nanstd(a, 0) + 1e-9
    z = lambda v: np.where(np.isfinite(v), (v - mu) / sd, 0)
    Z = z(a); return z(q) @ np.linalg.solve(Z.T @ Z + np.eye(Z.shape[1]), Z.T @ (b - b.mean())) + b.mean()


def trees(a, b, q):
    import lightgbm as lgb
    par = dict(objective='regression', learning_rate=.05, num_leaves=15, min_data_in_leaf=30, lambda_l2=1., verbose=-1, num_threads=4, seed=0,
               deterministic=True, force_row_wise=True)
    return lgb.train(par, lgb.Dataset(a, b), 200).predict(q)


def loyo(d, X, fit):
    e = np.zeros(len(d))
    for y in YEARS:
        te = (d.year == y).values; e[te] = fit(X[~te], d.y.values[~te], X[te]) - d.y.values[te]
    return e


def diff(e, b, group):
    """difference in RMSE with a 95% interval from resampling whole groups."""
    u, ix = np.unique(group, return_inverse=True); n = np.bincount(ix); s, r = np.bincount(ix, e ** 2), np.bincount(ix, b ** 2)
    k = np.random.default_rng(0).integers(0, len(u), (5000, len(u))); m = n[k].sum(1)
    x = np.sqrt(s[k].sum(1) / m) - np.sqrt(r[k].sum(1) / m)
    return f'{np.sqrt((e ** 2).mean()) - np.sqrt((b ** 2).mean()):+.3f} [{np.percentile(x, 2.5):+.3f}, {np.percentile(x, 97.5):+.3f}]'


def cmd_test():
    d = pd.read_csv(OUT / 'rows.csv'); rng = np.random.default_rng(0)
    sh = d[WX].copy()   # control: every row of a day gets another day's weather (same year), from a random row of that day
    for y in YEARS:
        days = d.day[d.year == y].unique(); to = dict(zip(days, rng.permutation(days)))
        for a, b in to.items():
            q = np.flatnonzero(d.day == a); sh.iloc[q] = d[WX].values[rng.choice(np.flatnonzero(d.day == b), len(q))]
    h, w = d[HIST].values, d[WX].values
    arms = {'history': h, '+ weather': np.hstack([h, w]), '+ shuffled weather (control)': np.hstack([h, sh.values])}
    rm = lambda e: np.sqrt((e ** 2).mean()); E = {(f, a): loyo(d, X, fit) for f, fit in (('trees', trees), ('ridge', ridge)) for a, X in arms.items()}
    L = [f'# Observed weather and 12 h growth, leave one year out (development; {len(d)} fire-days, {d.fire.nunique()} fires, {d.day.nunique()} days)', '',
         'Lower is better. Primary: trees, + weather minus history, days resampled.', '',
         '| model | features | log-RMSE | minus history (days resampled) | minus history (fires resampled) |', '|---|---|---|---|---|']
    for (f, a), e in E.items():
        b = E[f, 'history']; L.append(f'| {f} | {a} | {rm(e):.3f} | ' + (' | |' if a == 'history' else f'{diff(e, b, d.day)} | {diff(e, b, d.fire)} |'))
    L += ['', '## By held-out year and growth size (trees)', '', '| rows | n | history | + weather | difference (days resampled) |', '|---|---|---|---|---|']
    big = d.y >= d.y.quantile(.9); b, e = E['trees', 'history'], E['trees', '+ weather']
    for name, q in [(str(y), d.year == y) for y in YEARS] + [('biggest 10% growth', big), ('the rest', ~big)]:
        q = q.values; L.append(f'| {name} | {q.sum()} | {rm(b[q]):.3f} | {rm(e[q]):.3f} | {diff(e[q], b[q], d.day[q])} |')
    r = b - 0  # history residual = predicted - observed
    L += ['', 'Rank correlation of what history misses (observed minus predicted) with each weather input: ' +
          ', '.join(f'{c} {pd.Series(-r).corr(d[c], method="spearman"):+.2f}' for c in WX) + '.']
    (OUT / 'results.md').write_text('\n'.join(L) + '\n'); log.info('\n' + '\n'.join(L))


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(filename)s:%(lineno)d %(message)s',
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(OUT / 'past_weather.log')])
    {'fetch': cmd_fetch, 'test': cmd_test}[sys.argv[1]]()
