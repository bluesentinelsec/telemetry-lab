"""Stage 2 of the campaign analysis: facts.json (every number the paper cites) and fig.pkl (arrays for figs.py).

Reads the per-run rows written by measure.py. The repetition count is taken from the data.
usage: analyze.py <measure dir> <out dir> [expected campaign ID]
"""
import json, glob, collections as co, statistics as st, sys, pickle
from pathlib import Path
import numpy as np
from scipy import stats
from provenance import validate
D = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
def load(sub): return [json.loads(l) for f in sorted(glob.glob(f'{D}/{sub}/*.jsonl')) for l in open(f)]
LP, WP, LC, WC = load('lp'), load('wp'), load('lc'), load('wc')
LCFG = ['linux-c-musl', 'linux-c-glibc', 'linux-rust-musl', 'linux-rust-gnu', 'linux-cpp-libstdcxx', 'linux-cpp-libcxx', 'linux-go-static', 'linux-go-cgo']
WCFG = ['windows-c-msvcrt', 'windows-c-ucrt', 'windows-rust-gnu', 'windows-rust-msvc-dynamic', 'windows-cpp-libstdcxx', 'windows-cpp-libcxx', 'windows-go-static', 'windows-go-cgo']
WB = ['msvcrt', 'ucrt', 'rust-gnu', 'rust-msvc-dynamic', 'libstdcxx', 'libcxx', 'go-static', 'go-cgo']
def short(c):
    c = c.replace('linux-', '').replace('windows-', '')
    for a, b in (('cpp-', 'C++ '), ('c-', 'C '), ('rust-', 'Rust '), ('go-', 'Go ')):
        if c.startswith(a): return b + c[len(a):]
    return {'msvcrt': 'C msvcrt', 'ucrt': 'C ucrt', 'libstdcxx': 'C++ libstdcxx', 'libcxx': 'C++ libcxx'}.get(c, c)
campaign = validate(D, {'linux': {'primitives': LP, 'composites': LC},
                        'windows': {'primitives': WP, 'composites': WC}},
                    sys.argv[3] if len(sys.argv) > 3 else None)
REPS = campaign['repetitions']
F = {'campaign': campaign, 'repetitions': REPS, 'hosts': dict(linux=len({r['host'] for r in LP}), windows=len({r['host'] for r in WP})), 'rows': dict(linux_primitives=len(LP), windows_primitives=len(WP), linux_composites=len(LC), windows_composites=len(WC))}
G = {'manifest_sha256': campaign['manifest_sha256']}  # arrays for figures

def icc(groups):  # one-way ICC(1) for equal group size k
    if len(groups) < 2: return None
    g = np.array(groups, float); k = g.shape[1]; n = g.shape[0]
    msb = k * g.mean(1).var(ddof=1); msw = ((g - g.mean(1, keepdims=True)) ** 2).sum() / (n * (k - 1))
    return float((msb - msw) / (msb + (k - 1) * msw)) if msb + msw > 0 else None

def paired(rows):
    hosts = {r['host'] for r in rows if r['rep'] == 2}
    return [r for r in rows if r['host'] in hosts and r['rep'] in (1, 2)]


paired_windows = paired(WP)
paired_linux = paired(LP)
F['paired_hosts'] = {os: len({r['host'] for r in rows})
                     for os, rows in [('linux', paired_linux), ('windows', paired_windows)]}
samples = [('linux', LP, LCFG), ('windows', WP, WCFG)]
if paired_windows:
    for label, rep in [('windows_first', 1), ('windows_second', 2)]:
        samples.append((label, [r for r in paired_windows if r['rep'] == rep], WCFG))

for osn, P, cfgs in samples:
    cases = sorted({r['case'] for r in P}); cell = co.defaultdict(list); byhost = co.defaultdict(lambda: co.defaultdict(dict))
    for r in P: cell[(r['case'], r['config'])].append(r['events']); byhost[(r['case'], r['config'])][r['host']][r['rep']] = r['events']
    N = len(cell[(cases[0], cfgs[0])])  # runs per build and behavior
    med = np.array([[st.median(cell[(c, g)]) for g in cfgs] for c in cases]); lo = np.array([[min(cell[(c, g)]) for g in cfgs] for c in cases]); hi = np.array([[max(cell[(c, g)]) for g in cfgs] for c in cases])
    cv = np.array([[np.std(cell[(c, g)]) / np.mean(cell[(c, g)]) for g in cfgs] for c in cases])
    full = osn in ('linux', 'windows')
    iccs = {k: (icc([[h[1], h[2]] for h in v.values() if 1 in h and 2 in h]) if full else None) for k, v in byhost.items()}
    valid_iccs = [v for v in iccs.values() if v is not None]
    rep_ratio = []
    if full:
        for hosts in byhost.values():
            pairs = [h for h in hosts.values() if 1 in h and 2 in h]
            if pairs:
                rep_ratio.append(sum(h[1] for h in pairs) / sum(h[2] for h in pairs))
    # separation: pairs of builds within a case whose ranges over all runs do not overlap
    sep = tot = same = 0; ident = []
    for i, c in enumerate(cases):
        for a in range(len(cfgs)):
            for b in range(a + 1, len(cfgs)):
                tot += 1
                if lo[i, a] > hi[i, b] or lo[i, b] > hi[i, a]: sep += 1
                if med[i, a] == med[i, b]: same += 1; ident.append((c, short(cfgs[a]), short(cfgs[b])))
    kw = {c: stats.kruskal(*[cell[(c, g)] for g in cfgs]) for c in cases
          if N >= 5 and len({n for g in cfgs for n in cell[(c, g)]}) > 1}
    eps = {c: float((kw[c].statistic - len(cfgs) + 1) / (len(cfgs) * N - len(cfgs))) for c in kw}
    floor = {g: st.median(cell[('empty', g)]) for g in cfgs}
    nonempty = [c for c in cases if c != 'empty']
    share = {g: st.median(floor[g] / st.median(cell[(c, g)]) for c in nonempty) for g in cfgs}
    tot_med = {g: float(sum(st.median(cell[(c, g)]) for c in cases)) for g in cfgs}
    types = {g: co.Counter() for g in cfgs}; tyb = {g: co.Counter() for g in cfgs}; etypes = {g: co.Counter() for g in cfgs}; names_e = {g: co.Counter() for g in cfgs}
    bpe = co.defaultdict(lambda: [0, 0]); span = co.defaultdict(list); td = co.defaultdict(list)
    for r in P:
        types[r['config']].update(r['types']); tyb[r['config']].update(r['type_bytes']); bpe[r['config']][0] += r['bytes']; bpe[r['config']][1] += r['events']
        if r['case'] == 'empty':
            etypes[r['config']].update(r['types']); names_e[r['config']].update(r['names']); span[r['config']].append(r['span_ms'])
            if r.get('teardown') is not None: td[r['config']].append(r['teardown'])
    # Hold out alternate hosts in sorted order, preserving whole hosts across splits.
    vocab = sorted({n for r in P for n in r['names']}); vi = {n: i for i, n in enumerate(vocab)}
    def vec(r):
        v = np.zeros(len(vocab))
        for n, c in r['names'].items(): v[vi[n]] = np.log1p(c)
        return v
    host_ids = sorted({r['host'] for r in P})
    held_out = set(host_ids[1::2])
    train = [r for r in P if r['host'] not in held_out]
    test = [r for r in P if r['host'] in held_out]
    cen = co.defaultdict(list)
    for r in train: cen[(r['case'], r['config'])].append(vec(r))
    keys = list(cen); C = np.array([np.mean(cen[k], 0) for k in keys])
    ok = ok_cnt = 0; conf = co.Counter()
    cmed = {k: st.median(r['events'] for r in train if (r['case'], r['config']) == k) for k in keys}
    for r in test:
        d = ((C - vec(r)) ** 2).sum(1); pred = keys[int(d.argmin())][1]; ok += pred == r['config']
        if pred != r['config']: conf[(short(r['config']), short(pred))] += 1
        p2 = min((g for g in cfgs), key=lambda g: abs(cmed[(r['case'], g)] - r['events'])); ok_cnt += p2 == r['config']
    F[f'{osn}_primitives'] = dict(
        cases=cases, builds=[short(g) for g in cfgs], runs_per_cell=N,
        median={c: {short(g): float(med[i, j]) for j, g in enumerate(cfgs)} for i, c in enumerate(cases)},
        range={c: {short(g): [int(lo[i, j]), int(hi[i, j])] for j, g in enumerate(cfgs)} for i, c in enumerate(cases)},
        floor={short(g): floor[g] for g in cfgs}, floor_ratio=round(max(floor.values()) / min(floor.values()), 1),
        floor_range={short(g): [min(cell[('empty', g)]), max(cell[('empty', g)])] for g in cfgs},
        total_median={short(g): tot_med[g] for g in cfgs}, total_ratio=round(max(tot_med.values()) / min(tot_med.values()), 1),
        per_case_ratio={c: round(float(med[i].max() / med[i].min()), 1) for i, c in enumerate(cases)},
        cv=dict(median=float(np.median(cv)), p90=float(np.percentile(cv, 90)), max=float(cv.max()), zero_variance_cells=int((cv == 0).sum()), cells=int(cv.size),
                by_build={short(g): float(np.median(cv[:, j])) for j, g in enumerate(cfgs)}) if N > 1 else None,
        icc_median=float(np.median(valid_iccs)) if valid_iccs else None,
        rep1_over_rep2=dict(median=float(np.median(rep_ratio)), min=min(rep_ratio), max=max(rep_ratio)) if rep_ratio else None,
        separated_pairs=[sep, tot], identical_median_pairs=[same, ident[:40]],
        kruskal=dict(min_H=float(min(k.statistic for k in kw.values())), max_p=float(max(k.pvalue for k in kw.values())), epsilon2_min=min(eps.values()), epsilon2_median=float(np.median(list(eps.values()))), cases=list(kw)) if kw else None,
        floor_share_pct={short(g): round(100 * share[g], 1) for g in cfgs},
        bytes_per_event={short(g): round(bpe[g][0] / bpe[g][1], 1) for g in cfgs},
        bytes_per_run_median={short(g): float(np.median([r['bytes'] for r in P if r['config'] == g])) for g in cfgs},
        types_all={short(g): dict(types[g]) for g in cfgs}, types_empty_per_run={short(g): {k: v / N for k, v in etypes[g].items()} for g in cfgs},
        distinct_names_empty={short(g): len(names_e[g]) for g in cfgs},
        top_names_empty={short(g): [(n, round(c / N, 1)) for n, c in names_e[g].most_common(8)] for g in cfgs},
        span_ms_empty={short(g): round(st.median(span[g]), 2) for g in cfgs},
        teardown_empty={short(g): dict(sorted(co.Counter(td[g]).items())) for g in cfgs} if td else None,
        fingerprint=dict(test_runs=len(test), histogram_accuracy=ok / len(test), count_only_accuracy=ok_cnt / len(test), confusions=conf.most_common(6)) if test else None)
    G[osn] = dict(cases=cases, cfgs=cfgs, med=med, lo=lo, hi=hi, cv=cv, empty={g: cell[('empty', g)] for g in cfgs}, types={g: dict(types[g]) for g in cfgs},
                  etypes={g: {k: v / N for k, v in etypes[g].items()} for g in cfgs}, share=share, floor=floor, cell={f'{c}|{g}': cell[(c, g)] for c in cases for g in cfgs})
    seqs = {short(r['config']): r['seq'] for r in P if r.get('seq') and r['host'] == host_ids[0]}
    F[f'{osn}_primitives']['empty_sequence_sample'] = {k: v[:400] for k, v in seqs.items()} if osn == 'linux' else None
    if osn.startswith('windows'):
        im = {short(g): sorted(n[6:] for n in names_e[g] if n.startswith('image:') and names_e[g][n] >= 0.95 * N) for g in cfgs}
        common = set.intersection(*map(set, im.values()))
        F[f'{osn}_primitives']['images_empty'] = {g: dict(count=len(v), beyond_common=sorted(set(v) - common)) for g, v in im.items()}
        F[f'{osn}_primitives']['images_common'] = sorted(common)

# ---------------- Linux composites (Falco)
act = [r for r in LC if r['mode'] == 'active']
for r in act: r['hit'] = bool(r['fired']) or bool(r['rescored'])
cases = sorted({r['case'] for r in act}); fire = co.defaultdict(lambda: [0, 0, 0])
for r in act: f = fire[(r['case'], r['config'])]; f[0] += r['hit']; f[1] += 1; f[2] += bool(r['fired'])
rule = {r['case']: r['target_rule'] for r in act}
diff = {c: {short(g): fire[(c, g)][0] for g in LCFG} for c in cases if len({fire[(c, g)][0] for g in LCFG}) > 1}
nt = co.defaultdict(lambda: co.defaultdict(list))
for r in act: nt[r['case']][short(r['config'])].append(r['n_target'])
mult = {}
for c, v in nt.items():
    m = {g: round(float(np.mean(x)), 2) for g, x in v.items()}
    if max(m.values()) - min(m.values()) > .5 and min(m.values()) > 0 and not c.endswith('container_launch'): mult[c] = dict(rule=rule[c], mean_target_alerts=m)
F['linux_detection'] = dict(
    rules=len(cases), active_runs=len(act), control_runs=sum(r['mode'] == 'control' for r in LC), negative_runs=sum(r['mode'] == 'negative' for r in LC),
    recorded_misses=sum(not r['fired'] for r in act), rescored_container_runs=sum(r['rescored'] is not None for r in act), rescored_recovered=sum(bool(r['rescored']) for r in act),
    misses_after_rescore=sum(not r['hit'] for r in act), differing_rules={c: dict(rule=rule[c], fired=v) for c, v in diff.items()},
    rules_uniform_all_fire=sum(all(fire[(c, g)][0] == fire[(c, g)][1] for g in LCFG) for c in cases),
    control_target_fired=sum(bool(r['fired']) for r in LC if r['mode'] == 'control'), control_alerts=sum(r['alerts'] for r in LC if r['mode'] == 'control'),
    negative_alerts=sum(r['alerts'] for r in LC if r['mode'] == 'negative'), retried_runs=sum((r.get('attempt') or 1) > 1 for r in LC),
    retried_by_build=dict(co.Counter(short(r['config']) for r in LC if (r.get('attempt') or 1) > 1)),
    alerts_per_active_run={short(g): round(float(np.mean([r['alerts'] for r in act if r['config'] == g])), 3) for g in LCFG},
    alert_bytes_per_active_run={short(g): round(float(np.mean([r['alert_bytes'] for r in act if r['config'] == g]))) for g in LCFG},
    multiplicity=mult, container_recorded_rate={c: {short(g): fire[(c, g)][2] for g in LCFG} for c in cases if c.endswith('container_launch')},
    runs_per_rule_and_build=REPS, upper95_if_zero_pct=round(100 * (1 - 0.025 ** (1 / REPS)), 2))
G['lfire'] = {c: [fire[(c, g)][0] for g in LCFG] for c in cases}; G['lrule'] = rule

# ---------------- Windows composites (Sysmon + Sigma)
wact = [r for r in WC if r['mode'] == 'active']; out = co.defaultdict(lambda: [0, 0])
for r in wact: o = out[(r['profile'], r['case'], r['build'])]; o[0] += r['outcome'] == 'alert'; o[1] += 1
pcs = sorted({(p, c) for p, c, _ in out})
wdiff = {f'{p}/{c}': {short(b): out[(p, c, b)][0] for b in WB} for p, c in pcs if len({out[(p, c, b)][0] for b in WB}) > 1}
chi = {}
for k, v in wdiff.items():
    a = np.array([[x, REPS - x] for x in v.values()])
    chi[k] = float(stats.chi2_contingency(a)[1]) if a.sum(axis=0).min() >= 5 * len(a) else None
std = [r for r in WC if r['profile'] == 'standard']
GROUPS = [('Image load (7)', {7}), ('Process create/terminate (1, 5)', {1, 5}), ('Registry (12-14)', {12, 13, 14}), ('Process access (10)', {10}),
          ('File events (2, 11, 15, 23, 26, 29)', {2, 11, 15, 23, 26, 29}), ('Other', None)]
def grp(i):
    for n, s in GROUPS:
        if s and i in s: return n
    return 'Other'
sysm = {}; cellw = co.defaultdict(list)
for r in std: cellw[(r['case'], r['mode'], r['build'])].append(r['events'])
for b in WB:
    rr = [r for r in std if r['build'] == b]; g = co.Counter(); gb = co.Counter(); ids = co.Counter(); tid = co.Counter()
    for r in rr:
        for k, v in r['by_id'].items(): g[grp(int(k))] += v; ids[k] += v
        for k, v in r['bytes_by_id'].items(): gb[grp(int(k))] += v
        tid.update(r.get('target_ids') or {})
    ev = sum(r['events'] for r in rr); by = sum(r['bytes'] for r in rr); procs = sum(r['processes'] for r in rr)
    sysm[short(b)] = dict(runs=len(rr), events_per_run=round(ev / len(rr), 2), bytes_per_run=round(by / len(rr)), bytes_per_event=round(by / ev), groups_per_run={k: round(v / len(rr), 3) for k, v in g.items()},
        group_bytes_per_run={k: round(v / len(rr), 1) for k, v in gb.items()}, image_loads_per_process=round(sum(r['image_loads'] for r in rr) / procs, 2),
        non_image_events_per_run=round(sum(r['events'] - r['image_loads'] for r in rr) / len(rr), 3), image_share_pct=round(100 * g['Image load (7)'] / ev, 1),
        image_byte_share_pct=round(100 * gb['Image load (7)'] / by, 1), target_share_pct=round(100 * sum(r['target_records'] for r in rr) / ev, 2),
        target_byte_share_pct=round(100 * sum(r['target_bytes'] for r in rr) / by, 2), target_event_ids=dict(tid),
        control_runs_with_any_alert=sum(bool(r['alerts']) for r in rr if r['mode'] == 'control'), control_runs=sum(r['mode'] == 'control' for r in rr),
        alerts_per_run=round(sum(r['alerts'] for r in rr) / len(rr), 2))
cvw = [np.std(v) / np.mean(v) for v in cellw.values() if np.mean(v) > 0]
inc = {b: co.Counter(x for r in std if r['build'] == b for x in r['alert_rules']) for b in WB}
incc = {b: co.Counter(x for r in std if r['build'] == b and r['mode'] == 'control' for x in r['alert_rules']) for b in WB}
allr = sorted(set().union(*inc.values()))
incd = {k: dict(all_runs={short(b): inc[b].get(k, 0) for b in WB}, control_runs={short(b): incc[b].get(k, 0) for b in WB}) for k in allr
        if max(inc[b].get(k, 0) for b in WB) - min(inc[b].get(k, 0) for b in WB) > 0.05 * max(inc[b].get(k, 0) for b in WB) and max(inc[b].get(k, 0) for b in WB) > 50}
# which event ids carry the target match, per case
tcase = co.defaultdict(co.Counter)
for r in std:
    if r['mode'] == 'active': tcase[r['case']].update(r.get('target_ids') or {})
primary = {c: (v.most_common(1)[0][0] if v else None) for c, v in tcase.items()}
dl = co.defaultdict(co.Counter)
for f in glob.glob(f'{D}/wc/*.dll.json'):
    for b, c in json.load(open(f)).items(): dl[b].update(c)
nact = {b: sum(1 for r in std if r['build'] == b and r['mode'] == 'active') for b in WB}
always = {b: {n for n, c in dl[b].items() if c >= 0.5 * nact[b]} for b in WB}; common = set.intersection(*always.values())
F['windows_detection'] = dict(
    rules=len(pcs), active_runs=len(wact), control_runs=sum(r['mode'] == 'control' for r in WC), outcomes=dict(co.Counter(r['outcome'] for r in WC)),
    by_profile=dict(co.Counter(r['profile'] for r in WC)), differing={k: dict(alerts=v, chi2_p=chi[k]) for k, v in wdiff.items()},
    rules_uniform_all_alert=sum(all(out[(p, c, b)][0] == out[(p, c, b)][1] for b in WB) for p, c in pcs), control_non_pass=sum(r['outcome'] != 'control-pass' for r in WC if r['mode'] == 'control'),
    recovery_rows=sum(r['recovery'] for r in WC), recovery_hosts=len({r['host'] for r in WC if r['recovery']}), recovery_cases=sorted({r['case'] for r in WC if r['recovery']}), later_capture_rows=sum((r['capture'] or 0) > 0 for r in WC), incidental_rule_differences=incd,
    rule_ids={f'{p}/{c}': next(r['rule_id'] for r in wact if r['profile'] == p and r['case'] == c) for p, c in pcs if f'{p}/{c}' in wdiff})
F['sysmon'] = dict(by_build=sysm, ratio=round(max(v['events_per_run'] for v in sysm.values()) / min(v['events_per_run'] for v in sysm.values()), 2),
    cv=dict(median=float(np.median(cvw)), p90=float(np.percentile(cvw, 90))) if REPS > 1 else None, target_primary_event_id=dict(co.Counter(primary.values())),
    cases_with_image_load_target=sorted(c for c, v in tcase.items() if '7' in v), runtime_dlls={short(b): sorted(always[b] - common) for b in WB}, common_dlls=len(common))
G['wout'] = {f'{p}/{c}': [out[(p, c, b)][0] for b in WB] for p, c in pcs}; G['sysm'] = sysm; G['GROUPS'] = [g for g, _ in GROUPS]
F['windows_first_run_effect'] = F['linux_first_run_effect'] = None
F['sysmon']['events_per_run_by_rep'] = None
if paired_linux:
    F['linux_first_run_effect'] = {short(g): round(float(np.mean([r['events'] for r in paired_linux if r['config'] == g and r['rep'] == 1]) / np.mean([r['events'] for r in paired_linux if r['config'] == g and r['rep'] == 2])), 4) for g in LCFG}
if paired_windows:
    paired_standard = paired(std)
    fr = {}
    for g in WCFG:
        e1 = [r for r in paired_windows if r['config'] == g and r['case'] == 'empty' and r['rep'] == 1]; e2 = [r for r in paired_windows if r['config'] == g and r['case'] == 'empty' and r['rep'] == 2]
        t1 = co.Counter(); t2 = co.Counter()
        for r in e1: t1.update(r['types'])
        for r in e2: t2.update(r['types'])
        allc = [st.median(r['events'] for r in paired_windows if r['config'] == g and r['case'] == c and r['rep'] == 1) / st.median(r['events'] for r in paired_windows if r['config'] == g and r['case'] == c and r['rep'] == 2) for c in G['windows']['cases']]
        i1 = co.Counter(); i2 = co.Counter()
        for r in e1: i1.update(n for n in r['names'] if n.startswith('image:'))
        for r in e2: i2.update(n for n in r['names'] if n.startswith('image:'))
        fr[short(g)] = dict(modules_only_on_first=sorted(n[6:] for n in i1 if i1[n] >= .9 * len(e1) and i2[n] <= .1 * len(e2)), first=st.median(r['events'] for r in e1), second=st.median(r['events'] for r in e2), extra_by_kind={k: round((t1[k] - t2[k]) / len(e1), 1) for k in t1 if abs(t1[k] - t2[k]) >= 0.5 * len(e1)},
                            ratio_all_cases=[round(min(allc), 3), round(float(np.median(allc)), 3), round(max(allc), 3)])
    F['windows_first_run_effect'] = fr
    F['sysmon']['events_per_run_by_rep'] = {short(b): [round(float(np.mean([r['events'] for r in paired_standard if r['build'] == b and r['rep'] == k])), 2) for k in (1, 2)] for b in WB}
    G['wempty_rep'] = {g: [[r['events'] for r in paired_windows if r['config'] == g and r['case'] == 'empty' and r['rep'] == k] for k in (1, 2)] for g in WCFG}
json.dump(F, open(OUT / 'facts.json', 'w'), indent=1, allow_nan=False); pickle.dump(G, open(OUT / 'fig.pkl', 'wb'))
print('facts written:', OUT / 'facts.json')
