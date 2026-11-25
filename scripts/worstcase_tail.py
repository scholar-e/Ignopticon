#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Does the worst case catch the big, unpredictable fire-days? The frozen entry-35 worst case (data/worstcase3/calibration.json,
w = 1, A = m(class) * 0.171 * size^0.696, earliest arrival over the local members) applied unchanged, graded on capture
(share of FEDS +12 h burnable growth inside it). Groups frozen before any capture was computed:
  all; big = top 10% of fire-days by observed growth km2; surprise = top 10% by observed growth / G(size) (G = the size law).

  worstcase_tail.py            entry 41: Aug 3-5 (11 members) + Aug 12-14 (adj1)          -> data/worstcase_tail/results.md
  worstcase_tail.py freeze     k for the recent-growth worst case, BEFORE any Aug 6-7 run:  -> data/worstcase_tail/rule.json
                               k = q90 over the Aug 2-5 fire-days (all seen before) of observed burnable growth / (rate x 12 h),
                               rate = persist_size.rate_cells_h (last ~24 h of FEDS growth); fire-days with rate 0 or none left out
  worstcase_tail.py test [ISSUE...]  Aug 6-7 (default) once: current worst case vs A' = max(A, k x rate x 12 h), same cell order -> results_0607.md
"""
import datetime as dt, json, os, sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['WORSTCASE_OUT'] = 'data/worstcase3'
import worstcase_calibrate as wc
import persist_size as S
from selfcal_adj import load_toa

ROOT = S.ROOT
OUT = ROOT / 'data/worstcase_tail'; OUT.mkdir(parents=True, exist_ok=True)
cal = wc.params()
G = lambda s: cal['a'] * s ** cal['b']


def collect(issues, k=None):
    rows = []
    for issue in issues:
        S.set_issue(issue); wc.ws.ISSUE, wc.ws.DAY, wc.ws.MULTI = S.W.ISSUE, S.W.DAY, S.W.MULTI
        for fire, base in S.fires_for(issue):
            if not (base / 'run.json').exists():
                continue
            P = wc.load(fire, str(base))
            if P is None:
                continue
            O = wc.observed(P) & P['burnable']
            if not O.any():
                continue
            c, p, A = wc.area_for(P['size_km2'], cal)
            o = wc.order_for(P, p['w'])
            cell = P['cell']

            def take(area_km2):
                sel = np.zeros(O.size, bool); sel[o[:int(min(len(o), max(0, round(area_km2 / cell))))]] = True
                return sel.reshape(O.shape)
            sel = take(A)
            t0, v0, *_ = load_toa(base); plain = v0 & (t0 > 0) & (t0 <= 12 * 3600) & ~P['start'] & P['burnable']
            rate = S.rate_cells_h(fire, O.shape, P['tf'], P['crs'], P['burnable'])
            r = dict(issue=issue[:10], fire=fire, cls=c, size_km2=P['size_km2'], members=len(P['used']), obs_km2=O.sum() * cell,
                     expected_km2=G(P['size_km2']), persist12_km2=None if rate is None else rate * 12 * cell,
                     wc_km2=sel.sum() * cell, wc_hit_km2=(sel & O).sum() * cell,
                     plain_km2=plain.sum() * cell, plain_hit_km2=(plain & O).sum() * cell)
            if k is not None:
                sel2 = take(max(A, k * (r['persist12_km2'] or 0.0)))
                r.update(wcp_km2=sel2.sum() * cell, wcp_hit_km2=(sel2 & O).sum() * cell)
            rows.append(r)
            print(fire, round(r['obs_km2'], 2), flush=True)
    d = pd.DataFrame(rows)
    d['surprise'] = d.obs_km2 / d.expected_km2
    return d


def summ(x, label, arms):
    r = dict(group=label, n=len(x), obs_km2=x.obs_km2.sum())
    for a in arms:
        cap = x[f'{a}_hit_km2'] / x.obs_km2
        r.update({f'{a}_capture_pooled': x[f'{a}_hit_km2'].sum() / x.obs_km2.sum(), f'{a}_ge80': (cap >= 0.8).mean(),
                  f'{a}_area_per_obs': x[f'{a}_km2'].sum() / x.obs_km2.sum()})
    return r


def report(d, blocks, arms, title, out):
    md = [title, '', 'big / surprise = top 10% of fire-days in that block by observed growth km2 / by observed growth over the size law G(size). '
          'geN = share of fire-days with capture >= 80%.', '']
    for blk, x in blocks:
        big = x.obs_km2 >= x.obs_km2.quantile(0.9); sur = x.surprise >= x.surprise.quantile(0.9)
        t = [summ(x, 'all', arms), summ(x[big], 'big (top 10% growth)', arms), summ(x[sur], 'surprise (top 10% growth / G)', arms),
             summ(x[~big], 'rest (bottom 90% growth)', arms)]
        md += [f'## {blk}', '', pd.DataFrame(t).round(3).to_markdown(index=False), '']
        for lab, q in [('big', big), ('surprise', sur)]:
            y = x[q].copy()
            for a in arms:
                y[f'{a}_capture'] = y[f'{a}_hit_km2'] / y.obs_km2
            cols = ['issue', 'fire', 'cls', 'size_km2', 'obs_km2', 'expected_km2', 'persist12_km2', 'surprise'] + \
                   [c for a in arms for c in (f'{a}_km2', f'{a}_capture')]
            md += [f'{lab} fire-days:', '', y[cols].round(2).to_markdown(index=False), '']
    (OUT / out).write_text('\n'.join(md) + '\n')
    print('\n'.join(md))


def cmd_entry41():
    d = collect(['2026-08-03T12:00', '2026-08-04T12:00', '2026-08-05T12:00', '2026-08-12T12:00', '2026-08-13T12:00', '2026-08-14T12:00'])
    d.to_csv(OUT / 'rows.csv', index=False)
    report(d, [('Aug 3-5 (11 members)', d[d.issue < '2026-08-10']), ('Aug 12-14 (adj1 only)', d[d.issue > '2026-08-10'])],
           ['wc', 'plain'], '# Worst case (entry 35, frozen) on held-out issues: capture of FEDS +12 h burnable growth', 'results.md')


def cmd_freeze():
    rule = OUT / 'rule.json'
    if rule.exists():
        sys.exit(f'{rule} exists: the rule is frozen')
    rows = [r for i in ['2026-08-02T12:00', '2026-08-03T12:00', '2026-08-04T12:00', '2026-08-05T12:00'] for r in S.collect([i])]
    ratio = np.array([r['n_obs'] / (r['rate_cells_h'] * 12) for r in rows if r['rate_cells_h']])
    k = float(np.quantile(ratio, 0.9))
    rule.write_text(json.dumps(dict(frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), k=k, quantile=0.9,
                                    fit_on='Aug 2-5 12Z where_skill fire-days (all used before)', n=len(ratio),
                                    n_without_rate=len(rows) - len(ratio), ratio_quantiles={q: float(np.quantile(ratio, q)) for q in (0.5, 0.75, 0.9)},
                                    area='A_new = max(A_entry35, k * rate_cells_h * 12 h * cell km2); same cell order (w = 1)',
                                    test='Aug 6-7 12Z, scored once', doc=__doc__), indent=1))
    print(rule.read_text())


def cmd_test(issues=('2026-08-06T12:00', '2026-08-07T12:00')):
    k = json.loads((OUT / 'rule.json').read_text())['k']
    d = collect(list(issues), k=k)
    tag = issues[0][8:10] + issues[-1][8:10]; lab = f'Aug {int(issues[0][8:10])}-{int(issues[-1][8:10])}'
    d.to_csv(OUT / f'rows_{tag}.csv', index=False)
    report(d, [(f'{lab} (11 members)', d)], ['wc', 'wcp', 'plain'],
           f'# Worst case on {lab} (scored once): wc = entry 35; wcp = max(wc area, k x recent growth x 12 h), k = {k:.2f} frozen before the runs',
           f'results_{tag}.md')


if __name__ == '__main__':
    a = sys.argv[1:]
    {'freeze': cmd_freeze, 'test': lambda: cmd_test(*([a[1:]] if a[1:] else []))}.get(a[0] if a else '', cmd_entry41)()
