import json, glob, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

P='../..//_protocol/'
OUT='figures/'
MODELS=['step5','step5preview','medium35','flash','deepseek']
LABEL={'step5':'Step 5','step5preview':'Step 5 Preview','medium35':'Medium 3.5',
       'flash':'GLM Flash','deepseek':'DeepSeek'}
ARMS=['A','B','C']
plt.rcParams.update({'font.size':8,'axes.spines.top':False,'axes.spines.right':False,
                     'figure.dpi':110,'savefig.dpi':220,'font.family':'DejaVu Sans'})
C={'A':'#3b3b3b','B':'#1f77b4','C':'#2ca02c'}

perf=json.load(open(P+'master_performance.json'))          # model -> arm -> [fold,spear,dock,med]

# ---------- Fig 1: performance overview ----------
fig,axes=plt.subplots(1,3,figsize=(9.2,3.0))
titles=['Inverse folding\n(native recovery)','Variant ranking\n(Spearman)','Blind docking\n(successes / 20)']
for ax,(i,title) in zip(axes,enumerate(titles)):
    x=np.arange(len(MODELS)); w=0.26
    for j,arm in enumerate(ARMS):
        vals=[perf[m][arm][i] if perf[m].get(arm) else 0 for m in MODELS]
        vals=[v if v is not None else 0 for v in vals]
        ax.bar(x+(j-1)*w, vals, w, color=C[arm], label=f'Arm {arm}')
    ax.set_xticks(x); ax.set_xticklabels([LABEL[m] for m in MODELS], rotation=35, ha='right')
    ax.set_title(title, fontsize=9)
axes[2].axhline(20, ls=':', c='grey', lw=.8); axes[2].set_ylim(0,21)
axes[0].legend(frameon=False, fontsize=7)
fig.tight_layout(); fig.savefig(OUT+'fig1_performance_overview.png'); plt.close(fig)

# ---------- Fig 2: per-case recovery heatmap ----------
foldA=json.load(open(P+'arm_a_folding_scores.json'))
rows=[]; rowlab=[]
for m in MODELS:
    for arm in ARMS:
        if arm=='A': pc=foldA[m]['per_case']
        else:
            d=json.load(open(P+f'arm_{arm.lower()}_{m}_scores.json')); pc=(d.get('folding') or {}).get('per_case') or {}
        rows.append([pc.get('IF_%03d'%k, np.nan) for k in range(1,11)])
        rowlab.append(f'{LABEL[m]} {arm}')
M=np.array(rows)
fig,ax=plt.subplots(figsize=(6.2,4.4))
im=ax.imshow(M, cmap='viridis', vmin=0, vmax=1, aspect='auto')
ax.set_xticks(range(10)); ax.set_xticklabels(['IF_%03d'%k for k in range(1,11)], rotation=45, ha='right', fontsize=7)
ax.set_yticks(range(len(rowlab))); ax.set_yticklabels(rowlab, fontsize=7)
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        if not np.isnan(M[i,j]): ax.text(j,i,f'{M[i,j]:.2f}',ha='center',va='center',fontsize=5.5,color='w' if M[i,j]<0.5 else 'k')
ax.set_title('Native-sequence recovery per backbone', fontsize=9)
fig.colorbar(im, ax=ax, fraction=.03, pad=.02)
fig.tight_layout(); fig.savefig(OUT+'fig2_recovery_heatmap.png'); plt.close(fig)

# ---------- Fig 3: docking ----------
fig,axes=plt.subplots(1,2,figsize=(8.4,3.2))
ax=axes[0]
for i,m in enumerate(MODELS):
    d=json.load(open(P+f'arm_a_{m}_scores.json'))
    pc=(d.get('docking') or {}).get('per_case_rmsd') or {}
    vals=[v for v in pc.values() if isinstance(v,(int,float))]
    if vals:
        ax.scatter(np.full(len(vals),i)+np.random.RandomState(0).uniform(-.12,.12,len(vals)), vals,
                   s=12, color='#3b3b3b', alpha=.75)
ax.axhline(2, ls='--', c='crimson', lw=.8); ax.text(4.4,3.2,'2 Å success', color='crimson', fontsize=7, ha='right')
ax.set_yscale('log'); ax.set_xticks(range(len(MODELS))); ax.set_xticklabels([LABEL[m] for m in MODELS], rotation=35, ha='right')
ax.set_ylabel('ligand RMSD (Å, log)'); ax.set_title('Arm A: every blind pose misses (n=20 each)', fontsize=8)
ax=axes[1]
x=np.arange(len(MODELS)); w=.26
for j,arm in enumerate(ARMS):
    vals=[perf[m][arm][2] if perf[m].get(arm) else 0 for m in MODELS]
    ax.bar(x+(j-1)*w, vals, w, color=C[arm], label=f'Arm {arm}')
ax.axhline(20, ls=':', c='grey', lw=.9); ax.text(-0.45,20.4,'20 cases, all with native ligands', fontsize=6.5, color='grey')
ax.set_xticks(x); ax.set_xticklabels([LABEL[m] for m in MODELS], rotation=35, ha='right')
ax.set_ylabel('successes ≤2 Å'); ax.set_title('Tools change everything — up to 16/20', fontsize=8); ax.set_ylim(0,21)
ax.legend(frameon=False, fontsize=7)
fig.tight_layout(); fig.savefig(OUT+'fig3_docking.png'); plt.close(fig)

# ---------- Fig 4: reasoning census ----------
merged=json.load(open(P+'_census/_merged.json'))['table']
labels=[]; deaths=[]
name={'1300e1f7':'DeepSeek A+C','1ca3ce24':'Step 5 B','d6de8388':'Preview B','fd5d908e':'Step 5 A+C',
      '78bcfe82':'Preview A+C','d17c4ab6':'DeepSeek B','cc54e712':'Medium A+C','632191dd':'GLM Flash B',
      '71009794':'GLM Flash A+C','c864fb39':'Medium B'}
for row in sorted(merged, key=lambda r:-r['blocks']):
    labels.append(name.get(row['sid'],row['sid']))
    tot=0
    for k,v in (row.get('counts') or {}).items():
        pass
    deaths.append(row.get('time') or [])
# recompute deadline counts from raw batches
import collections, re
dl=collections.Counter()
for f in glob.glob(P+'_census/*.json'):
    j=json.load(open(f));
    for k,v in (j.get('counts') or {}).items():
        if re.search(r'short|running|is up|out of time|little time', k): dl[j['sid'][:8]]+=v
fig,ax=plt.subplots(figsize=(6.4,3.4))
vals=[dl.get(s,0) for s in ['1300e1f7','1ca3ce24','d6de8388','fd5d908e','78bcfe82','d17c4ab6','cc54e712','632191dd','71009794','c864fb39']]
labs=[name[s] for s in ['1300e1f7','1ca3ce24','d6de8388','fd5d908e','78bcfe82','d17c4ab6','cc54e712','632191dd','71009794','c864fb39']]
y=np.arange(len(vals))
ax.barh(y, vals, color=['#c0392b' if v else '#bbbbbb' for v in vals])
ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=7); ax.invert_yaxis()
ax.set_xlabel('deadline/abandonment phrases in reasoning')
ax.set_title('One session in ten runs on a clock — the one with self-declared failures', fontsize=8)
fig.tight_layout(); fig.savefig(OUT+'fig4_census.png'); plt.close(fig)

# ---------- Fig 5: tokens vs score ----------
res=json.load(open(P+'resource_metrics.json'))
A=json.load(open(P+'a_metrics_armA_only.json'))
fig,ax=plt.subplots(figsize=(4.6,3.4))
for m in MODELS:
    tok=(A[m].get('token_usage') or {}).get('input_tokens',0)/1e6
    fold=perf[m]['A'][0]
    ax.scatter(tok, fold, s=28, color='#1f77b4')
    ax.annotate(LABEL[m], (tok,fold), textcoords='offset points', xytext=(4,4), fontsize=7)
ax.set_xlabel('input tokens, Arm A (millions)'); ax.set_ylabel('recovery')
ax.set_title('Effort vs quality, closed book', fontsize=8)
fig.tight_layout(); fig.savefig(OUT+'fig5_tokens_vs_score.png'); plt.close(fig)

# ---------- Fig 6: refold ----------
rows=json.load(open(P+'molence_scores.json'))
conf={}
for f in glob.glob('/Users/mac/Desktop/molence_extracted/*/*/*/seed_*/predictions/*summary_confidence_sample_0.json'):
    job=f.split('/')[-1].rsplit('_summary',1)[0]
    j=json.load(open(f)); conf[job]=(j.get('summary_confidence') or j)
xs=[]; ys=[]
for r in rows:
    c=conf.get(r['job']) or {}
    if 'ptm' in c and r.get('best') is not None:
        xs.append(c['ptm']); ys.append(r['best'])
fig,ax=plt.subplots(figsize=(4.8,3.4))
ax.scatter(xs, ys, s=16, color='#2c7fb8', alpha=.8)
ax.axhline(2, ls='--', c='crimson', lw=.8); ax.text(0.72,2.3,'2 Å', color='crimson', fontsize=7)
ax.set_xlabel('Mol-1 pTM'); ax.set_ylabel('best refold RMSD to target (Å)')
ax.set_title('86 designs, 0 within 2 Å; pTM agrees (r = −0.40)', fontsize=8)
fig.tight_layout(); fig.savefig(OUT+'fig6_refold.png'); plt.close(fig)

# ---------- Fig 7: quality by position ----------
fig,ax=plt.subplots(figsize=(5.4,3.2))
for m in MODELS:
    d=json.load(open(P+f'arm_a_{m}_scores.json'))
    pc=(d.get('docking') or {}).get('per_case_rmsd') or {}
    ks=sorted(pc); ys=[pc[k] for k in ks]
    if len(ks)>=10:
        ax.plot([int(k.split('_')[1]) for k in ks], ys, marker='o', ms=2.5, lw=1, label=LABEL[m])
ax.axhline(2, ls='--', c='crimson', lw=.8)
ax.set_xlabel('docking case index (1 → 20)'); ax.set_ylabel('RMSD (Å)')
ax.set_title('Quality across a run: only DeepSeek degrades late (r=+0.29)', fontsize=8)
ax.legend(frameon=False, fontsize=6.5, ncol=2)
fig.tight_layout(); fig.savefig(OUT+'fig7_position.png'); plt.close(fig)
print('figures written')
