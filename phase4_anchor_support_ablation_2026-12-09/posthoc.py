"""POST-HOC exploratory analysis, defined after seeing phase-4 results. Not a preregistered endpoint."""
import csv, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent
rows = list(csv.DictReader((ROOT / 'per_image.csv').open(encoding='utf-8-sig')))
trends = list(csv.DictReader((ROOT / 'trends.csv').open(encoding='utf-8-sig')))
arms = sorted({(r['anchor'], r['support']) for r in rows})
out = []
for v in ['hard', 'feather2mm']:
    for a, s in arms:
        sub = [r for r in rows if r['variant'] == v and (r['anchor'], r['support']) == (a, s)]
        sat = sorted({r['case'] for r in sub if float(r['metal_line_peak']) >= 99.999})
        big = []
        for k in sorted({r['case'] for r in sub}):
            x = np.array([float(r['metal_line_peak']) for r in sub if r['case'] == k]); d = np.diff(x)
            if np.ptp(x) > 0 and (-d).max() > 0.10 * np.ptp(x): big.append(k)
        out.append(dict(variant=v, anchor=a, support=s, saturated_images=sum(float(r['metal_line_peak']) >= 99.999 for r in sub),
                        saturated_cases=sat, material_reversal_count=len(big), material_reversal_cases=big))
# Claims made in RESULTS.md, checked rather than eyeballed.
key = lambda v, a, s, f: [(t['case'], t['up'], t['monotone']) for t in trends if (t['variant'], t['anchor'], t['support'], t['feature']) == (v, a, s, f)]
checks = {}
for v in ['hard', 'feather2mm']:
    checks[f'{v}_frozen_anchor_equals_auto_all_features'] = all(
        key(v, 'auto', sup, f) == key(v, 'frozen', sup, f) for sup in ['adaptive', 'frozen']
        for f in ['metal_line_peak', 'metal_line_top3', 'metal_line_prominence'])
fails = lambda a, s: sorted(t['case'] for t in trends if (t['variant'], t['anchor'], t['support'], t['feature']) == ('hard', a, s, 'metal_line_peak') and t['monotone'] == 'False')
checks['hard_default_failures'] = fails('auto', 'adaptive'); checks['hard_official_frozen_failures'] = fails('official', 'frozen')
checks['overlap'] = sorted(set(checks['hard_default_failures']) & set(checks['hard_official_frozen_failures']))
(ROOT / 'posthoc.json').write_text(json.dumps(dict(note='POST-HOC exploratory; defined after results', rows=out, claim_checks=checks),
                                              ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(checks, ensure_ascii=False, indent=1))
