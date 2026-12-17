"""Stage 3 of the campaign analysis: figures from facts.json and fig.pkl.

usage: figs.py <out dir written by analyze.py>
"""
import json, pickle, sys
from pathlib import Path
from textwrap import fill
from hashlib import sha256
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import Patch
OUT = Path(sys.argv[1]); (OUT / 'fig').mkdir(exist_ok=True)
F = json.load(open(OUT / 'facts.json')); G = pickle.load(open(OUT / 'fig.pkl', 'rb'))
if G['manifest_sha256'] != F['campaign']['manifest_sha256']:
    raise ValueError('Figure data and facts came from different campaigns')
INK, INK2, AXIS, GRID = '#191919', '#666666', '#c2c2c2', '#e7e7e7'
CAT = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
FAM = {'C': CAT[0], 'C++': CAT[1], 'Rust': CAT[2], 'Go': CAT[3]}
SEQ = LinearSegmentedColormap.from_list('seq', ['#ffffff', '#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'])
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.edgecolor': AXIS, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                     'text.color': INK, 'axes.titlesize': 9, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'figure.dpi': 220, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
def fam(s): return 'C++' if s.startswith('C++') else s.split()[0]
def clean(ax, grid='x'):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis=grid, color=GRID, linewidth=.6); ax.set_axisbelow(True); ax.tick_params(length=0)
def famlegend(ax, **kw): ax.legend(handles=[Patch(color=FAM[k], label=k) for k in FAM], frameon=False, fontsize=6.8, ncol=4, **kw)
LPf, WPf = F['linux_primitives'], F['windows_primitives']
LB, WBn = LPf['builds'], WPf['builds']
REPS = F['repetitions']

# F1 Linux heatmap of medians
gl = G['linux']; M = gl['med']; rows = gl['cases']
fig, ax = plt.subplots(figsize=(6.9, 4.1)); norm = LogNorm(M.min(), M.max()); ax.imshow(M, cmap=SEQ, norm=norm, aspect='auto')
for i in range(len(rows)):
    for j in range(8):
        v = M[i, j]; r, g, b, _ = SEQ(norm(v)); ax.text(j, i, f'{v:g}', ha='center', va='center', fontsize=6.6, color='#ffffff' if .2126*r+.7152*g+.0722*b < .55 else INK)
ax.set_xticks(range(8), [b.replace(' ', '\n') for b in LB]); ax.xaxis.tick_top(); ax.set_yticks(range(len(rows)), [r.replace('_', ' ') for r in rows]); ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.set_xticks(np.arange(-.5, 8), minor=True); ax.set_yticks(np.arange(-.5, len(rows)), minor=True); ax.grid(which='minor', color='#ffffff', linewidth=1.2); ax.tick_params(which='minor', length=0)
ax.set_title(f'Linux kernel events per run: median of {REPS} runs, by behavior and build', pad=26)
fig.savefig(OUT / 'fig/f1_linux_heatmap.png'); plt.close(fig)

# F2 compares all empty runs, even when a host contributed only one run.
fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.9), gridspec_kw={'wspace': .47})
for ax, facts, title in zip(axes, (LPf, WPf), ('Linux (eBPF)', 'Windows (ETW)')):
    labels = facts['builds']
    y = np.arange(len(labels))
    values = [facts['floor'][b] for b in labels]
    limit = max(pair[1] for pair in facts['floor_range'].values())
    ax.barh(y, values, color=[FAM[fam(b)] for b in labels], height=.62)
    for i, b in enumerate(labels):
        lo, hi = facts['floor_range'][b]
        if hi > lo:
            ax.plot([lo, hi], [i, i], color=INK, linewidth=1, marker='|')
        ax.text(hi + limit * .025, i, f'{values[i]:g}', va='center', fontsize=7)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    clean(ax)
    ax.set_xlim(0, limit * 1.3)
    ax.set_xlabel('Events per run')
    ax.set_title(title, fontsize=8.5)
fig.suptitle('Empty program • median and range across all runs', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
fig.savefig(OUT / 'fig/f2_floor.png'); plt.close(fig)

# F3 composition of the Linux floor: counts and shares by syscall category
TYPES = ['memory', 'signals', 'threads & scheduling', 'file & fs', 'process', 'resources & info']
def tv(b, t):
    e = LPf['types_empty_per_run'][b]
    if t == 'process': return e.get('process', 0) + e.get('process (exec/exit)', 0)
    if t == 'resources & info': return e.get('resources & info', 0) + e.get('network', 0) + e.get('other syscalls', 0)
    return e.get(t, 0)
fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.9), sharey=True, gridspec_kw={'wspace': .08})
for ax, share in zip(axes, (False, True)):
    left = np.zeros(8); tot = np.array([sum(tv(b, t) for t in TYPES) for b in LB])
    for k, t in enumerate(TYPES):
        v = np.array([tv(b, t) for b in LB]); v = 100 * v / tot if share else v
        ax.barh(np.arange(8), v, left=left, color=CAT[k], height=.64, edgecolor='#ffffff', linewidth=1, label={'process': 'process (exec, exit)', 'resources & info': 'resources, info & other'}.get(t, t)); left += v
    ax.set_yticks(np.arange(8), LB); clean(ax)
    if share: ax.set_xlim(0, 100); ax.set_xlabel('share of events (%)'); ax.set_title('Composition', fontsize=8.5)
    else:
        ax.set_xlim(0, max(left)*1.2); ax.set_xlabel(f'events per run (mean of {REPS})'); ax.set_title('Volume', fontsize=8.5); ax.invert_yaxis()
        for yi, vi in enumerate(left): ax.text(vi + 5, yi, f'{vi:.0f}', va='center', fontsize=7)
axes[0].legend(ncol=6, fontsize=6.5, frameon=False, loc='lower left', bbox_to_anchor=(-0.32, -0.36), columnspacing=1.1, handlelength=1.2)
fig.suptitle('What the Linux startup events are: syscall categories of the empty program', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
fig.savefig(OUT / 'fig/f3_composition.png'); plt.close(fig)

# F4 repeatability: all runs for three behaviors, Linux
fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.7), sharey=True, gridspec_kw={'wspace': .08}); rng = np.random.default_rng(7)
for ax, case in zip(axes, ('empty', 'tcp_client', 'process_exec')):
    for yi, (g, b) in enumerate(zip(gl['cfgs'], LB)):
        v = np.array(gl['cell'][f'{case}|{g}']); ax.scatter(v, yi + rng.uniform(-.22, .22, len(v)), s=3.2, color=FAM[fam(b)], alpha=.55, linewidth=0)
    ax.set_xscale('log'); ax.set_xlim(min(8, gl['lo'].min()*.9), max(700, gl['hi'].max()*1.1)); ax.set_xticks([10, 30, 100, 300], ['10', '30', '100', '300']); ax.minorticks_off(); clean(ax); ax.set_title(case.replace('_', ' '), fontsize=8.5)
    ax.set_yticks(range(8), LB)
axes[0].invert_yaxis(); axes[1].set_xlabel(f"kernel events per run (log scale); one dot per run, {REPS} runs per build on {F['hosts']['linux']} hosts")
fig.suptitle('Repeatability: every run of three Linux behaviors', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
fig.savefig(OUT / 'fig/f4_repeatability.png'); plt.close(fig)

# F5 Sysmon events per run by event type and build
sy = F['sysmon']['by_build']; GR = G['GROUPS']; SB = WBn
fig, ax = plt.subplots(figsize=(7.1, 2.9)); left = np.zeros(8)
for k, n in enumerate(GR):
    v = np.array([sy[b]['groups_per_run'].get(n, 0) for b in SB]); ax.barh(np.arange(8), v, left=left, color=CAT[k], height=.64, edgecolor='#ffffff', linewidth=1, label=n); left += v
for yi, b in enumerate(SB): ax.text(left[yi] + .4, yi, f"{sy[b]['events_per_run']:.1f} events · {sy[b]['bytes_per_run']/1024:.1f} KiB", va='center', fontsize=7)
ax.set_yticks(np.arange(8), SB); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, max(left)*1.55); ax.set_xlabel(f"Sysmon events per run attributed to the measured program (mean of {sy[SB[0]]['runs']:,} runs per build)")
ax.legend(ncol=3, fontsize=6.5, frameon=False, loc='lower left', bbox_to_anchor=(-0.02, 1.0)); ax.set_title('Windows detection telemetry (Sysmon) per build, by event type', pad=30)
fig.savefig(OUT / 'fig/f5_sysmon.png'); plt.close(fig)

# F6 detection outcomes that depend on the build (every rule whose outcome differs; none are named here)
LD, WD = F['linux_detection'], F['windows_detection']
lrows = [(fill(case.replace('_', ' '), 34), [v['fired'][b] for b in LB])
         for case, v in LD['differing_rules'].items()]
wrows = [(fill(case.replace('_', ' '), 34), [v['alerts'][b] for b in SB])
         for case, v in WD['differing'].items()]
panels = [(r, c, f'{os} target alerts per {REPS} active runs by build')
          for r, c, os in ((lrows, LB, 'Linux'), (wrows, SB, 'Windows')) if r]
if not panels:
    fig, ax = plt.subplots(figsize=(7.1, 1.2))
    ax.axis('off')
    ax.text(.5, .5, 'Target alert counts were equal across builds for every case.', ha='center')
    fig.savefig(OUT / 'fig/f6_detection.png')
    plt.close(fig)
if panels:
    fig, axes = plt.subplots(len(panels), 1, figsize=(7.1, sum(1.4 + .37*len(r) for r, _, _ in panels)),
                             gridspec_kw={'hspace': .9, 'height_ratios': [len(r) for r, _, _ in panels]}, squeeze=False)
    for ax, (rows_, cols, title) in zip(axes[:, 0], panels):
        A = np.array([r[1] for r in rows_], float); mx = REPS
        ax.imshow(A / mx, cmap=SEQ, vmin=0, vmax=1.15, aspect='auto')
        for i in range(A.shape[0]):
            for j in range(8):
                ax.text(j, i, f'{A[i, j]:.0f}', ha='center', va='center', fontsize=7.4, color='#ffffff' if A[i, j] / mx > .5 else INK, fontweight='bold')
        ax.set_xticks(range(8), [c.replace(' ', '\n').replace('msvc-dynamic', 'msvc-dyn.') for c in cols], fontsize=7.4); ax.xaxis.tick_top(); ax.set_yticks(range(len(rows_)), [r[0] for r in rows_], fontsize=7); ax.tick_params(length=0); ax.set_xlim(-.5, 7.5)
        ax.add_patch(plt.Rectangle((-.5, -.5), 8, len(rows_), fill=False, edgecolor=AXIS, linewidth=.8, clip_on=False))
        for sp in ax.spines.values(): sp.set_visible(False)
        ax.set_xticks(np.arange(-.5, 8), minor=True); ax.set_yticks(np.arange(-.5, len(rows_)), minor=True); ax.grid(which='minor', color='#ffffff', linewidth=1.5); ax.tick_params(which='minor', length=0)
        ax.set_title(title, fontsize=8.2, pad=28)
    fig.savefig(OUT / 'fig/f6_detection.png'); plt.close(fig)

# F7 data reduction: where the volume is and what detection uses
fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.9), gridspec_kw={'wspace': .5})
ax = axes[0]; sh = [LPf['floor_share_pct'][b] for b in LB]
ax.barh(np.arange(8), sh, color=[FAM[fam(b)] for b in LB], height=.62, edgecolor='#ffffff', linewidth=1)
for yi, v in enumerate(sh): ax.text(v + 1.5, yi, f'{v:.0f}%', va='center', fontsize=7)
ax.set_yticks(np.arange(8), LB); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, max(100, max(sh)*1.15)); ax.set_xlabel(f"Empty-to-behavior event ratio (%)\nMedian across {len(LPf['cases'])-1} behaviors")
ax.set_title('Linux kernel telemetry', fontsize=8.5)
ax = axes[1]; img = np.array([sy[b]['image_share_pct'] for b in SB]); tg = np.array([sy[b]['target_share_pct'] for b in SB]); other = 100 - img - tg
for k, (v, lab, col) in enumerate(((img, 'image loads (Event 7)', CAT[0]), (other, 'other events', '#c2c2c2'), (tg, 'events the target rules matched', CAT[7]))):
    ax.barh(np.arange(8), v, left=[0, img, img + other][k] if k else 0, color=col, height=.62, edgecolor='#ffffff', linewidth=1, label=lab)
for yi, b in enumerate(SB): ax.text(101.5, yi, f'{tg[yi]:.1f}%', va='center', fontsize=7)
ax.set_yticks(np.arange(8), SB); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, 112); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xlabel('share of Sysmon events from the measured program (%)\nlabel = share the target rules matched')
ax.set_title('Windows Sysmon telemetry', fontsize=8.5); ax.legend(frameon=False, fontsize=6.5, loc='lower left', bbox_to_anchor=(-0.42, -0.46), ncol=3, columnspacing=1.0, handlelength=1.2)
fig.suptitle('Baseline volume and target event shares', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
fig.savefig(OUT / 'fig/f7_reduction.png'); plt.close(fig)
figures = {path.name: sha256(path.read_bytes()).hexdigest() for path in (OUT / 'fig').glob('f*.png')}
(OUT / 'fig' / 'index.json').write_text(json.dumps(dict(manifest_sha256=G['manifest_sha256'], figures=figures), indent=2))
print('figures', sorted(figures))
