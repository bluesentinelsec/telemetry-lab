"""Stage 3 of the campaign analysis: figures from facts.json and fig.pkl.

usage: figs.py <out dir written by analyze.py>
"""
import json, pickle, sys, statistics as st
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
OUT = Path(sys.argv[1]); (OUT / 'fig').mkdir(exist_ok=True)
F = json.load(open(OUT / 'facts.json')); G = pickle.load(open(OUT / 'fig.pkl', 'rb'))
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
LPf, W1, W2 = F['linux_primitives'], F['windows_first_primitives'], F['windows_second_primitives']
LB, WBn = LPf['builds'], W1['builds']; REPS = F['repetitions']; HALF = W1['runs_per_cell']

# F1 Linux heatmap of medians
gl = G['linux']; M = gl['med']; rows = gl['cases']
fig, ax = plt.subplots(figsize=(6.9, 4.1)); norm = LogNorm(10, 500); ax.imshow(M, cmap=SEQ, norm=norm, aspect='auto')
for i in range(len(rows)):
    for j in range(8):
        v = M[i, j]; r, g, b, _ = SEQ(norm(v)); ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=6.6, color='#ffffff' if .2126*r+.7152*g+.0722*b < .55 else INK)
ax.set_xticks(range(8), [b.replace(' ', '\n') for b in LB]); ax.xaxis.tick_top(); ax.set_yticks(range(len(rows)), [r.replace('_', ' ') for r in rows]); ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.set_xticks(np.arange(-.5, 8), minor=True); ax.set_yticks(np.arange(-.5, len(rows)), minor=True); ax.grid(which='minor', color='#ffffff', linewidth=1.2); ax.tick_params(which='minor', length=0)
ax.set_title(f'Linux kernel events per run: median of {REPS} runs, by behavior and build', pad=26)
fig.savefig(OUT / 'fig/f1_linux_heatmap.png'); plt.close(fig)

# F2 runtime floor: Linux (median + min-max of 200), Windows first vs second execution
fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.9), gridspec_kw={'wspace': .42})
ax = axes[0]; y = np.arange(8); v = [LPf['floor'][b] for b in LB]
ax.barh(y, v, color=[FAM[fam(b)] for b in LB], height=.62, edgecolor='#ffffff', linewidth=1)
for yi, b in zip(y, LB):
    lo, hi = LPf['floor_range'][b]
    if hi > lo: ax.plot([lo, hi], [yi, yi], color=INK, linewidth=1.1, solid_capstyle='butt'); ax.plot([lo, lo, hi, hi], [yi - .16, yi + .16, yi - .16, yi + .16], linestyle='none')
    for x in (lo, hi):
        if hi > lo: ax.plot([x, x], [yi - .16, yi + .16], color=INK, linewidth=1.1)
    ax.text(hi + 7, yi, f'{v[yi]:.0f}' + (f'  ({lo}–{hi})' if hi > lo else ''), va='center', fontsize=7)
ax.set_yticks(y, LB); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, 430); ax.set_xlabel(f'kernel events (eBPF)\nbar = median, whisker = min–max of {REPS} runs')
ax.set_title('Linux', fontsize=8.5); famlegend(ax, loc='lower right', bbox_to_anchor=(1.0, -0.47))
ax = axes[1]
for yi, b in enumerate(WBn):
    a, c = W1['floor'][b], W2['floor'][b]; col = FAM[fam(b)]
    ax.plot([c, a], [yi, yi], color=AXIS, linewidth=2, zorder=1)
    ax.scatter([a], [yi], s=34, color=col, zorder=3, edgecolor='#ffffff', linewidth=1); ax.scatter([c], [yi], s=34, facecolor='#ffffff', edgecolor=col, linewidth=1.6, zorder=3)
    ax.text(max(a, c) + 28, yi, f'{c:.0f}' if abs(a - c) < 8 else f'{c:.0f} → {a:.0f}', va='center', fontsize=7)
ax.set_yticks(range(8), WBn); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, 1330); ax.set_xlabel(f'kernel events (ETW)\nmedian of {HALF} runs each')
ax.set_title('Windows', fontsize=8.5)
ax.legend(handles=[Line2D([], [], marker='o', linestyle='none', markerfacecolor=INK2, markeredgecolor=INK2, markersize=5, label="first execution on a host"),
                   Line2D([], [], marker='o', linestyle='none', markerfacecolor='#ffffff', markeredgecolor=INK2, markeredgewidth=1.4, markersize=5, label='second execution')],
          frameon=False, fontsize=6.8, loc='lower right', bbox_to_anchor=(1.0, -0.47), ncol=2)
fig.suptitle('Startup and teardown telemetry: events emitted by a program that does nothing', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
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
        ax.set_xlim(0, 340); ax.set_xlabel(f'events per run (mean of {REPS})'); ax.set_title('Volume', fontsize=8.5); ax.invert_yaxis()
        for yi, vi in enumerate(left): ax.text(vi + 5, yi, f'{vi:.0f}', va='center', fontsize=7)
axes[0].legend(ncol=6, fontsize=6.5, frameon=False, loc='lower left', bbox_to_anchor=(-0.32, -0.36), columnspacing=1.1, handlelength=1.2)
fig.suptitle('What the Linux startup events are: syscall categories of the empty program', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
fig.savefig(OUT / 'fig/f3_composition.png'); plt.close(fig)

# F4 repeatability: all 200 runs for three behaviors, Linux
fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.7), sharey=True, gridspec_kw={'wspace': .08}); rng = np.random.default_rng(7)
for ax, case in zip(axes, ('empty', 'tcp_client', 'process_exec')):
    for yi, (g, b) in enumerate(zip(gl['cfgs'], LB)):
        v = np.array(gl['cell'][f'{case}|{g}']); ax.scatter(v, yi + rng.uniform(-.22, .22, len(v)), s=3.2, color=FAM[fam(b)], alpha=.55, linewidth=0)
    ax.set_xscale('log'); ax.set_xlim(8, 700); ax.set_xticks([10, 30, 100, 300], ['10', '30', '100', '300']); ax.minorticks_off(); clean(ax); ax.set_title(case.replace('_', ' '), fontsize=8.5)
    ax.set_yticks(range(8), LB)
axes[0].invert_yaxis(); axes[1].set_xlabel(f"kernel events per run (log scale); one dot per run, {REPS} runs per build on {F['hosts']['linux']} hosts")
fig.suptitle('Repeatability: every run of three Linux behaviors', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
fig.savefig(OUT / 'fig/f4_repeatability.png'); plt.close(fig)

# F5 Sysmon events per run by event type and build
sy = F['sysmon']['by_build']; GR = G['GROUPS']; SB = WBn
fig, ax = plt.subplots(figsize=(7.1, 2.9)); left = np.zeros(8)
for k, n in enumerate(GR):
    v = np.array([sy[b]['groups_per_run'].get(n, 0) for b in SB]); ax.barh(np.arange(8), v, left=left, color=CAT[k], height=.64, edgecolor='#ffffff', linewidth=1, label=n); left += v
for yi, b in enumerate(SB): ax.text(left[yi] + .4, yi, f"{sy[b]['events_per_run']:.1f} events · {sy[b]['bytes_per_run']/1024:.1f} KB", va='center', fontsize=7)
ax.set_yticks(np.arange(8), SB); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, 41); ax.set_xlabel(f"Sysmon events per run attributed to the measured program (mean of {sy[SB[0]]['runs']:,} runs per build)")
ax.legend(ncol=3, fontsize=6.5, frameon=False, loc='lower left', bbox_to_anchor=(-0.02, 1.0)); ax.set_title('Windows detection telemetry (Sysmon) per build, by event type', pad=30)
fig.savefig(OUT / 'fig/f5_sysmon.png'); plt.close(fig)

# F6 detection outcomes that depend on the build (every rule whose outcome differs; none are named here)
LD, WD = F['linux_detection'], F['windows_detection']
def wrap(t, n=38):
    words, lines = t.split(), ['']
    for w in words: lines[-1] = (lines[-1] + ' ' + w).strip() if len(lines[-1]) + len(w) < n else lines.append(w) or lines[-1]
    return '\n'.join(lines)
lrows = [(wrap(v['rule'] + ' (Falco)'), [v['fired'][b] for b in LB], REPS, '') for v in LD['differing_rules'].values()]
wrows = []
for title, v in WD['incidental_rule_differences'].items():
    if sum(v['control_runs'].values()): wrows.append((wrap(title + ' (Sigma), benign control runs'), [100 * v['control_runs'][b] / sy[b]['control_runs'] for b in SB], 100, '%'))
    else: wrows.append((wrap(title + ' (Sigma), malicious runs'), [v['all_runs'][b] for b in SB], REPS, ''))
panels = [(r, c, t) for r, c, t in ((lrows, LB, f'Linux: runs in which the rule alerted, of {REPS} malicious runs per build'),
          (wrows, SB, f"Windows: runs in which the rule alerted (of {REPS} malicious runs per build, or % of {sy[SB[0]]['control_runs']:,} benign runs)")) if r]
if panels:
    fig, axes = plt.subplots(len(panels), 1, figsize=(7.1, 1.75 * len(panels)), gridspec_kw={'hspace': .95}, squeeze=False)
    for ax, (rows_, cols, title) in zip(axes[:, 0], panels):
        A = np.array([r[1] for r in rows_], float); mx = np.array([[r[2]] * 8 for r in rows_], float)
        ax.imshow(A / mx, cmap=SEQ, vmin=0, vmax=1.15, aspect='auto')
        for i in range(A.shape[0]):
            for j in range(8):
                ax.text(j, i, f'{A[i, j]:.0f}{rows_[i][3]}', ha='center', va='center', fontsize=7.4, color='#ffffff' if A[i, j] / mx[i, j] > .5 else INK, fontweight='bold')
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
ax.set_yticks(np.arange(8), LB); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, 100); ax.set_xlabel('runtime startup + teardown as a share of a behavior\'s\nkernel events (median across 12 behaviors)')
ax.set_title('Linux kernel telemetry', fontsize=8.5)
ax = axes[1]; img = np.array([sy[b]['image_share_pct'] for b in SB]); tg = np.array([sy[b]['target_share_pct'] for b in SB]); other = 100 - img - tg
for k, (v, lab, col) in enumerate(((img, 'image loads (Event 7)', CAT[0]), (other, 'other events', '#c2c2c2'), (tg, 'events the target rules matched', CAT[7]))):
    ax.barh(np.arange(8), v, left=[0, img, img + other][k] if k else 0, color=col, height=.62, edgecolor='#ffffff', linewidth=1, label=lab)
for yi, b in enumerate(SB): ax.text(101.5, yi, f'{tg[yi]:.1f}%', va='center', fontsize=7)
ax.set_yticks(np.arange(8), SB); ax.invert_yaxis(); clean(ax); ax.set_xlim(0, 112); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xlabel('share of Sysmon events from the measured program (%)\nlabel = share the target rules matched')
ax.set_title('Windows Sysmon telemetry', fontsize=8.5); ax.legend(frameon=False, fontsize=6.5, loc='lower left', bbox_to_anchor=(-0.42, -0.46), ncol=3, columnspacing=1.0, handlelength=1.2)
fig.suptitle('Where the volume is, and how little of it the rules use', x=.02, ha='left', fontsize=9, fontweight='bold', y=1.03)
fig.savefig(OUT / 'fig/f7_reduction.png'); plt.close(fig)
print('figures', sorted(p.name for p in (OUT / 'fig').glob('*.png')))
