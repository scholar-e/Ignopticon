#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "rasterio", "scipy", "shapely>=2.1", "pyproj", "pandas", "tabulate", "pyarrow", "lightgbm", "pygrib"]
# ///
"""Out-of-sample models for the Aug 2 demo (entry 53): refit the learnedArea ridge (area_learn recipe) and the tight worst-case
constant c (worstcase_v2 recipe, target = A' pooled capture) on Aug 3-14 only, so no Aug 2 outcome is used. Writes
data/area_learn/model_no_aug2.json and data/worstcase_v2/rule_no_aug2.json; frozen files are not touched."""
import datetime as dt, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell_rank as C, area_learn as A, worstcase_v2 as W

issues = [f'2026-08-{d:02d}T12:00' for d in range(3, 15)]
fds = C.load_all(issues)
scores, fold = A.oof_cell(fds)  # OOF cell scores on Aug 3-14 feed log_exp, as in area_learn freeze
kind = json.loads((A.OUT / 'cv_summary.json').read_text())['kind']
M = A.ridge_fit(np.array([A.area_feats(fd, p) for fd, p in zip(fds, scores)]), np.array([A.target(fd['meta'], kind) for fd in fds]))
(A.OUT / 'model_no_aug2.json').write_text(json.dumps(M))
d = W.table(fds, scores, A.oof_area(fds, scores, fold, kind))
target = W.stats(d, 'wcp', (), 'cur')['pooled']
p = W.fit(d, 'geo', 'lrn', target)
(W.OUT / 'rule_no_aug2.json').write_text(json.dumps(dict(
    frozen=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), family='geo', order='lrn', const=list(p),
    target_pooled_capture=float(target), fit_on='Aug 3-14 fire-days (Aug 2 excluded, demo out of sample)', n=len(d), kind=kind,
    in_sample=W.stats(d, 'geo', p, 'lrn'), a_prime=W.stats(d, 'wcp', (), 'cur')), indent=1))
print(len(d), 'fire-days; c =', p, 'target', target, 'frozen c 8.838')

# Aug 14 demo fire 64659: the frozen model.json saw Aug 14 outcomes, so refit the same recipe on Aug 2-13 (days before the issue).
pre = C.load_all([f'2026-08-{d:02d}T12:00' for d in range(2, 14)])
s_pre, _ = A.oof_cell(pre)
M14 = A.ridge_fit(np.array([A.area_feats(fd, p) for fd, p in zip(pre, s_pre)]), np.array([A.target(fd['meta'], kind) for fd in pre]))
(A.OUT / 'model_before_aug14.json').write_text(json.dumps(M14))
print(len(pre), 'fire-days Aug 2-13 -> model_before_aug14.json')
