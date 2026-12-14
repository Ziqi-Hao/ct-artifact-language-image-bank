"""Figures for phase 4 (reads summary.json / per_image.csv; no recomputation)."""
import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
INK, MUTED, GRID, MARK = '#1f2328', '#6e7781', '#d0d7de', '#2f6db5'
summary = json.loads((ROOT / 'summary.json').read_text(encoding='utf-8'))
rows = list(csv.DictReader((ROOT / 'per_image.csv').open(encoding='utf-8-sig')))
LABEL = {'auto': '自动锚点', 'frozen': '冻结锚点(α=0)', 'official': '官方掩膜',
         'official_dilate1px': '官方掩膜+1px', 'official_erode1px': '官方掩膜−1px'}
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# Figure 1: scene counts per arm, hard, metal_line_peak (one series -> no legend).
fig, axs = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
for ax, metric, title in zip(axs, ['nondecreasing', 'endpoint_up'], ['全阶梯非降（主终点）', '端点上升']):
    sub = [e for e in summary if e['variant'] == 'hard' and e['feature'] == 'metal_line_peak']
    labels = [f"{LABEL[e['anchor']]} × {'自适应支持' if e['support'] == 'adaptive' else '冻结支持'}" for e in sub]
    y = np.arange(len(sub))[::-1]
    vals = [e[metric] for e in sub]
    ax.hlines(y, 0, vals, color=GRID, linewidth=2)
    ax.plot(vals, y, 'o', color=MARK, markersize=8)
    for yi, v in zip(y, vals): ax.text(v + .5, yi, f'{v}/29', va='center', color=INK, fontsize=9)
    ax.set_yticks(y, labels, fontsize=9); ax.set_xlim(0, 32); ax.set_title(title, color=INK, fontsize=11)
    ax.set_xlabel('场景数（29 个已见场景，不完整阶梯算失败）', color=MUTED, fontsize=9)
    for sp in ['top', 'right']: ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED)
fig.suptitle('hard 阶梯 · metal_line_peak · 锚点 × 支持区消融（诊断，非部署方法）', color=INK, fontsize=12)
fig.tight_layout(); fig.savefig(ROOT / 'arm_counts.png', dpi=150); plt.close(fig)

# Figure 2: per-scene peak ladders, auto×adaptive vs frozen×frozen (small multiples, same y).
alphas = [0, .25, .5, .75, 1]
fig, axs = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
for ax, (anc, sup) in zip(axs, [('auto', 'adaptive'), ('frozen', 'frozen'), ('official', 'adaptive')]):
    for case in sorted({r['case'] for r in rows}):
        v = [r['metal_line_peak'] for r in rows if (r['variant'], r['case'], r['anchor'], r['support']) == ('hard', case, anc, sup)]
        v = [float(x) if x not in ('', None) else np.nan for x in v]
        ax.plot(alphas, v, color=MARK, alpha=.45, linewidth=1)
    ax.set_title(f"{LABEL[anc]} × {'自适应支持' if sup == 'adaptive' else '冻结支持'}", color=INK, fontsize=10)
    ax.set_xlabel('金属外伪影插值 α', color=MUTED, fontsize=9); ax.grid(color=GRID, linewidth=.5)
    for sp in ['top', 'right']: ax.spines[sp].set_visible(False)
axs[0].set_ylabel('metal_line_peak (HU)', color=MUTED)
fig.suptitle('每条线一个场景（hard）；断线=该档不可测', color=INK, fontsize=11)
fig.tight_layout(); fig.savefig(ROOT / 'ladders_by_arm.png', dpi=150); plt.close(fig)
print('figures written')
