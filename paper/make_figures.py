#!/usr/bin/env python3
"""Regenerate all figures from results/. Latin Modern Roman to match the report.

Usage: python3 make_figures.py   (run from paper/)
"""
import collections
import glob
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'results'
OUT = HERE / 'figures'
OUT.mkdir(exist_ok=True)

# Latin Modern, the typeface of the report
for f in Path.home().joinpath('Library/Fonts').glob('lmroman*.otf'):
    try:
        font_manager.fontManager.addfont(str(f))
    except Exception:
        pass

plt.rcParams.update({
    'font.family': 'LMRoman10',
    'font.size': 8,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.linewidth': 0.6,
    'axes.edgecolor': '#333333',
    'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
    'figure.dpi': 120, 'savefig.dpi': 300,
    'legend.frameon': False,
    'pdf.fonttype': 42,
})

MODELS = ['step5', 'step5preview', 'medium35', 'flash', 'deepseek']
LABEL = {'step5': 'Step 5', 'step5preview': 'Step 5 Preview', 'medium35': 'Medium 3.5',
         'flash': 'GLM Flash', 'deepseek': 'DeepSeek'}
ARMS = ['A', 'B', 'C']
ARM_STYLE = {'A': ('#0072B2', 'closed book'),
             'B': ('#009E73', 'tools'),
             'C': ('#E69F00', 'tools + memory')}

# colour-blind safe categorical palette for models (Okabe-Ito)
MODEL_COLORS = {'step5': '#0072B2', 'step5preview': '#56B4E9', 'medium35': '#009E73',
                'flash': '#E69F00', 'deepseek': '#D55E00'}

perf = json.load(open(RESULTS / 'master_performance.json'))


def short(ax):
    ax.tick_params(labelsize=7)


# ---- Figure 1: overview, legend above the panels -------------------------
fig, axes = plt.subplots(1, 3, figsize=(6.6, 2.3))
titles = ['Inverse folding\n(native recovery)', 'Variant ranking\n(Spearman)',
          'Blind docking\n(successes / 20)']
x = np.arange(len(MODELS))
w = 0.26
for ax, (i, title) in zip(axes, enumerate(titles)):
    for j, arm in enumerate(ARMS):
        vals = [perf[m][arm][i] if perf[m].get(arm) else 0 for m in MODELS]
        vals = [v if v is not None else 0 for v in vals]
        ax.bar(x + (j - 1) * w, vals, w, color=ARM_STYLE[arm][0],
               edgecolor='white', linewidth=0.3)
    ax.set_xticks(x)
    ax.set_xticklabels([LABEL[m] for m in MODELS], rotation=32, ha='right', fontsize=6.5)
    ax.set_title(title, fontsize=8)
    ax.grid(axis='y', color='#e2e2e2', linewidth=0.5)
    ax.set_axisbelow(True)
axes[2].axhline(20, ls=':', c='#999999', lw=0.7)
axes[2].set_ylim(0, 21)
handles = [plt.Rectangle((0, 0), 1, 1, fc=ARM_STYLE[a][0]) for a in ARMS]
fig.subplots_adjust(top=0.70, bottom=0.24, left=0.07, right=0.98, wspace=0.30)
fig.legend(handles, [ARM_STYLE[a][1] for a in ARMS], loc='upper center',
           ncol=3, bbox_to_anchor=(0.5, 1.02), fontsize=7.5)
fig.savefig(OUT / 'fig1_performance_overview.png')
plt.close(fig)

# ---- Figure 2: recovery heatmap ------------------------------------------
foldA = json.load(open(RESULTS / 'arm_a_folding_scores.json'))
rows, rowlab = [], []
for m in MODELS:
    for arm in ARMS:
        if arm == 'A':
            pc = foldA[m]['per_case']
        else:
            d = json.load(open(RESULTS / f'arm_{arm.lower()}_{m}_scores.json'))
            pc = (d.get('folding') or {}).get('per_case') or {}
        rows.append([pc.get('IF_%03d' % k, np.nan) for k in range(1, 11)])
        rowlab.append(f'{LABEL[m]} {arm}')
M = np.array(rows)
fig, ax = plt.subplots(figsize=(5.4, 3.9))
im = ax.imshow(M, cmap='viridis', vmin=0, vmax=1, aspect='auto')
ax.set_xticks(range(10))
ax.set_xticklabels(['%d' % k for k in range(1, 11)], fontsize=7)
ax.set_xlabel('backbone case', fontsize=7.5)
ax.set_yticks(range(len(rowlab)))
ax.set_yticklabels(rowlab, fontsize=6.5)
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        if not np.isnan(M[i, j]):
            ax.text(j, i, f'{M[i,j]:.2f}', ha='center', va='center', fontsize=5.4,
                    color='white' if M[i, j] < 0.55 else '#1a1a0a')
ax.set_xticks(np.arange(-.5, 10, 1), minor=True)
ax.set_yticks(np.arange(-.5, len(rowlab), 1), minor=True)
ax.grid(which='minor', color='white', linewidth=0.7)
ax.tick_params(which='minor', length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.tick_params(length=0)
cb = fig.colorbar(im, ax=ax, fraction=0.028, pad=0.02)
cb.set_label('native-sequence recovery', fontsize=7)
cb.ax.tick_params(labelsize=6)
cb.outline.set_linewidth(0.4)
fig.tight_layout()
fig.savefig(OUT / 'fig2_recovery_heatmap.png')
plt.close(fig)

# ---- Figure 3: docking ----------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0))
ax = axes[0]
rng = np.random.RandomState(0)
for i, m in enumerate(MODELS):
    d = json.load(open(RESULTS / f'arm_a_{m}_scores.json'))
    pc = (d.get('docking') or {}).get('per_case_rmsd') or {}
    vals = [v for v in pc.values() if isinstance(v, (int, float))]
    if vals:
        ax.scatter(i + rng.uniform(-0.12, 0.12, len(vals)), vals, s=9,
                   color=MODEL_COLORS[m], alpha=0.85, linewidths=0)
ax.axhline(2, ls='--', c='#8c8c8c', lw=0.7)
ax.set_yscale('log')
ax.set_yticks([3, 5, 10, 20, 50])
ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
ax.minorticks_off()
ax.set_ylim(2, 80)
ax.set_xticks(range(len(MODELS)))
ax.set_xticklabels([LABEL[m] for m in MODELS], rotation=32, ha='right', fontsize=6.5)
ax.set_ylabel('ligand RMSD (Å), log scale', fontsize=7.5)
ax.set_title('(a) closed book: 0 of 100 poses', fontsize=8)
ax.grid(axis='y', color='#ededed', linewidth=0.5)
ax.set_axisbelow(True)

ax = axes[1]
for j, arm in enumerate(ARMS):
    vals = [perf[m][arm][2] if perf[m].get(arm) else 0 for m in MODELS]
    ax.bar(x + (j - 1) * w, vals, w, color=ARM_STYLE[arm][0], edgecolor='white', linewidth=0.3)
ax.axhline(20, ls=':', c='#999999', lw=0.7)
ax.set_xticks(x)
ax.set_xticklabels([LABEL[m] for m in MODELS], rotation=32, ha='right', fontsize=6.5)
ax.set_ylabel('successes (of 20)', fontsize=7.5, labelpad=2)
ax.set_ylim(0, 21)
ax.set_title('(b) with tools: up to 16', fontsize=8)
ax.grid(axis='y', color='#ededed', linewidth=0.5)
ax.set_axisbelow(True)
handles = [plt.Rectangle((0, 0), 1, 1, fc=ARM_STYLE[a][0]) for a in ARMS]
fig.subplots_adjust(top=0.80, bottom=0.24, left=0.08, right=0.98, wspace=0.26)
fig.legend(handles, [ARM_STYLE[a][1] for a in ARMS], loc='upper center',
           ncol=3, bbox_to_anchor=(0.5, 0.99), fontsize=7)
fig.savefig(OUT / 'fig3_docking.png')
plt.close(fig)

# ---- Figure 4: census, counted from the published transcripts -----------
import re as _re
ORDER = ['1300e1f7', '1ca3ce24', 'd6de8388', 'fd5d908e', '78bcfe82',
         'd17c4ab6', 'cc54e712', '632191dd', '71009794', 'c864fb39']
NAME = {'1300e1f7': 'DeepSeek A+C', '1ca3ce24': 'Step 5 B', 'd6de8388': 'Preview B',
        'fd5d908e': 'Step 5 A+C', '78bcfe82': 'Preview A+C', 'd17c4ab6': 'DeepSeek B',
        'cc54e712': 'Medium A+C', '632191dd': 'GLM Flash B', '71009794': 'GLM Flash A+C',
        'c864fb39': 'Medium B'}
DEADLINE = _re.compile(r'time is short|time is nearly up|time is running|'
                       r'running out of time|out of time|little time|no time left', _re.I)
vals = []
for s in ORDER:
    n = 0
    with open(RESULTS / 'transcripts' / f'{s}.jsonl') as fh:
        for line in fh:
            n += len(DEADLINE.findall(json.loads(line)['text']))
    vals.append(n)

fig, ax = plt.subplots(figsize=(5.0, 2.8))
y = np.arange(len(ORDER))
ax.barh(y, vals, color=['#D55E00' if v else '#C9D2DA' for v in vals], height=0.62)
ax.set_yticks(y)
ax.set_yticklabels([NAME[s] for s in ORDER], fontsize=6.8)
ax.invert_yaxis()
ax.set_xlim(0, 10)
ax.set_xlabel('deadline phrases in reasoning', fontsize=7.5)
ax.grid(axis='x', color='#eeeeee', lw=0.5)
ax.set_axisbelow(True)
for yi, v in zip(y, vals):
    if v:
        ax.text(v + 0.15, yi, str(v), va='center', fontsize=6.5, color='#D55E00')
fig.tight_layout()
fig.savefig(OUT / 'fig4_census.png')
plt.close(fig)

# ---- Figure 5: tokens vs score -------------------------------------------
A = json.load(open(RESULTS / 'a_metrics_armA_only.json'))
fig, ax = plt.subplots(figsize=(3.6, 2.8))
for m in MODELS:
    tok = (A[m].get('token_usage') or {}).get('input_tokens', 0) / 1e6
    fold = perf[m]['A'][0]
    ax.scatter(tok, fold, s=26, color=MODEL_COLORS[m], linewidths=0)
    ax.annotate(LABEL[m], (tok, fold), textcoords='offset points', xytext=(3, 3), fontsize=6.5)
ax.set_xlabel('input tokens, closed book (M)', fontsize=7.5)
ax.set_ylabel('native recovery', fontsize=7.5)
ax.grid(color='#ededed', linewidth=0.5)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(OUT / 'fig5_tokens_vs_score.png')
plt.close(fig)

# ---- Figure 6: refold -----------------------------------------------------
rows = json.load(open(RESULTS / 'molence_scores.json'))
conf = {}
for f in glob.glob('/Users/mac/Desktop/molence_extracted/*/*/*/seed_*/predictions/*summary_confidence_sample_0.json'):
    job = f.split('/')[-1].rsplit('_summary', 1)[0]
    j = json.load(open(f))
    conf[job] = (j.get('summary_confidence') or j)
xs, ys = [], []
for r in rows:
    c = conf.get(r['job']) or {}
    if 'ptm' in c and r.get('best') is not None:
        xs.append(c['ptm'])
        ys.append(r['best'])
fig, ax = plt.subplots(figsize=(3.9, 2.8))
xs_m = []
for r in rows:
    c = conf.get(r['job']) or {}
    if 'ptm' in c and r.get('best') is not None:
        name = r['job'].replace('armB_', '').replace('armC_', '')
        xs_m.append(name.split('_')[0])
for m in MODELS:
    px = [x for x, mm in zip(xs, xs_m) if mm == m]
    py = [y for y, mm in zip(ys, xs_m) if mm == m]
    if px:
        ax.scatter(px, py, s=12, color=MODEL_COLORS[m], alpha=0.85, linewidths=0,
                   label=LABEL[m])
ax.legend(fontsize=6, frameon=False, loc='upper right')
ax.axhline(2, ls='--', c='#8c8c8c', lw=0.7)
ax.text(0.03, 2.4, '2 Å', fontsize=6.5, color='#555555')
ax.set_xlabel('Mol-1 pTM', fontsize=7.5)
ax.set_ylabel('best refold RMSD to target (Å)', fontsize=7.5)
ax.grid(color='#ededed', linewidth=0.5)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(OUT / 'fig6_refold.png')
plt.close(fig)

# ---- Figure 7: quality by position (single linear axis from zero) --------
fig, ax = plt.subplots(figsize=(4.8, 3.0))
for m in MODELS:
    col = MODEL_COLORS[m]
    d = json.load(open(RESULTS / f'arm_a_{m}_scores.json'))
    pc = (d.get('docking') or {}).get('per_case_rmsd') or {}
    ks = sorted(pc)
    if len(ks) >= 10:
        ax.plot([int(k.split('_')[1]) for k in ks], [pc[k] for k in ks],
                marker='o', ms=1.9, lw=0.9, color=col, label=LABEL[m])

ax.axhline(2, ls='--', c='#D55E00', lw=0.9, zorder=0)
ax.annotate('2 Å success threshold, nothing reaches it',
            xy=(10.5, 2), xytext=(10.5, 13),
            fontsize=6, color='#D55E00', ha='center',
            arrowprops=dict(arrowstyle='-', color='#D55E00', lw=0.6))
ax.set_ylim(0, 70)
ax.set_xlim(0.5, 20.5)
ax.set_yticks([0, 10, 20, 30, 40, 50, 60, 70])
ax.set_xticks([1, 5, 10, 15, 20])
ax.set_xlabel('docking case index', fontsize=7.5)
ax.set_ylabel('ligand RMSD (Å)', fontsize=7.5)
ax.legend(fontsize=6, ncol=4, loc='lower center', bbox_to_anchor=(0.5, 1.0))
ax.grid(axis='y', color='#eeeeee', lw=0.5)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(OUT / 'fig7_position.png')
plt.close(fig)

print('figures regenerated in', OUT)
