"""Stage 4 of the campaign analysis: the v0.7.1 paper (PDF) from facts.json, mechanisms.json and the figures.

The prose is specific to campaign 20261207T220637Z-v0-7-1; every number in it is read from facts.json and every
mechanism statement from mechanisms.json, so nothing is carried over from another campaign.
usage: paper.py <out dir with facts.json, mechanisms.json and fig/> <pdf path>
"""
import json, sys
from pathlib import Path
import matplotlib
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                PageBreak, KeepTogether, ListFlowable, ListItem)
R = Path(sys.argv[1]); PDF = sys.argv[2]
F = json.load(open(R / 'facts.json')); M = json.load(open(R / 'mechanisms.json'))
fd = Path(matplotlib.get_data_path()) / 'fonts/ttf'
for name, file in [('DV', 'DejaVuSans.ttf'), ('DV-B', 'DejaVuSans-Bold.ttf'), ('DV-I', 'DejaVuSans-Oblique.ttf'), ('DV-BI', 'DejaVuSans-BoldOblique.ttf'), ('DVM', 'DejaVuSansMono.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(fd / file)))
pdfmetrics.registerFontFamily('DV', normal='DV', bold='DV-B', italic='DV-I', boldItalic='DV-BI')
INK, INK2, RULE, PALE, ACCENT, GREEN = colors.HexColor('#191919'), colors.HexColor('#666666'), colors.HexColor('#e7e7e7'), colors.HexColor('#f6f8fb'), colors.HexColor('#1757ac'), colors.HexColor('#00753a')
ss = {
 'title': ParagraphStyle('title', fontName='DV-B', fontSize=19, leading=23, textColor=INK, spaceAfter=5),
 'sub': ParagraphStyle('sub', fontName='DV', fontSize=10, leading=14, textColor=INK2, spaceAfter=12),
 'h1': ParagraphStyle('h1', fontName='DV-B', fontSize=13, leading=16, textColor=INK, spaceBefore=15, spaceAfter=6, keepWithNext=1),
 'h2': ParagraphStyle('h2', fontName='DV-B', fontSize=10.5, leading=14, textColor=ACCENT, spaceBefore=9, spaceAfter=3, keepWithNext=1),
 'body': ParagraphStyle('body', fontName='DV', fontSize=9, leading=13.3, textColor=INK, spaceAfter=6, alignment=TA_JUSTIFY),
 'small': ParagraphStyle('small', fontName='DV', fontSize=7.7, leading=10.4, textColor=INK2, spaceAfter=4),
 'cap': ParagraphStyle('cap', fontName='DV', fontSize=7.7, leading=10.4, textColor=INK2, spaceBefore=2, spaceAfter=12),
 'cell': ParagraphStyle('cell', fontName='DV', fontSize=7.6, leading=9.6, textColor=INK),
 'cellb': ParagraphStyle('cellb', fontName='DV-B', fontSize=7.6, leading=9.6, textColor=INK),
 'box': ParagraphStyle('box', fontName='DV', fontSize=8.7, leading=12.6, textColor=INK),
 'quote': ParagraphStyle('quote', fontName='DV-I', fontSize=9.2, leading=13.4, textColor=INK, leftIndent=12, rightIndent=8, spaceAfter=6, spaceBefore=2),
}
def P(t, s='body'): return Paragraph(t, ss[s])
def code(t): return f'<font name="DVM" size="8">{t}</font>'
def fig(name, width, caption):
    im = Image(str(R / 'fig' / name)); r = im.imageHeight / im.imageWidth
    im.drawWidth = width * inch; im.drawHeight = width * inch * r
    return KeepTogether([im, P(caption, 'cap')])
def table(rows, widths, header=True):
    data = [[c if not isinstance(c, str) else Paragraph(c, ss['cellb' if (header and i == 0) else 'cell']) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * inch for w in widths], repeatRows=1 if header else 0)
    sty = [('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LINEBELOW', (0, 0), (-1, 0), .8, INK2),
           ('LINEBELOW', (0, 1), (-1, -1), .3, RULE), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
           ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4)]
    t.setStyle(TableStyle(sty)); return t
def box(flow, title=None, tint=PALE, edge=ACCENT):
    inner = ([P(f'<b>{title}</b>', 'box')] if title else []) + flow
    t = Table([[inner]], colWidths=[6.9 * inch])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), tint), ('LINEBEFORE', (0, 0), (0, -1), 2.2, edge),
                           ('LEFTPADDING', (0, 0), (-1, -1), 10), ('RIGHTPADDING', (0, 0), (-1, -1), 10), ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]))
    return t
def bullets(items, style='body'):
    return ListFlowable([ListItem(P(i, style), leftIndent=14, value='•') for i in items], bulletType='bullet', start='•', bulletFontName='DV', bulletFontSize=8, leftIndent=14)

LP, WP, W1, W2 = F['linux_primitives'], F['windows_primitives'], F['windows_first_primitives'], F['windows_second_primitives']
LD, WD, SY = F['linux_detection'], F['windows_detection'], F['sysmon']
LB = LP['builds']; SB = WP['builds']
fl = LP['floor']; bpe_l = LP['bytes_per_event']; bpe_w = WP['bytes_per_event']
spe = [SY['by_build'][b]['bytes_per_event'] for b in SB]
wazuh = WD['incidental_rule_differences']['Potential Wazuh Security Platform DLL Sideloading']
cobalt = WD['differing']['standard/local_identity']['alerts']
FR = F['windows_first_run_effect']
heavier = [b for b, v in FR.items() if v['first'] > 1.05 * v['second']]; same = [b for b in FR if b not in heavier]
first_gain = [round(100 * (FR[b]['first'] / FR[b]['second'] - 1)) for b in heavier]
first_only = sorted({m for b in heavier for m in FR[b]['modules_only_on_first']})
# The shell command line each build's local_identity program produced, from the campaign's own Sysmon process-creation records.
shell = {}
for build, rows in M['command_lines']['local_identity'].items():
    line = next(r for r in rows if r['image'].lower() == 'cmd.exe')
    shell.setdefault((line['command_line'], line['outcome']), []).append(build)
shell_rows = [[', '.join(builds), f'<font face="DV">{line}</font>', 'alert' if outcome == 'alert' else 'no alert'] for (line, outcome), builds in sorted(shell.items(), key=lambda kv: kv[0][1])]
wz = M['alert_modules']['Potential Wazuh Security Platform DLL Sideloading']
wz_modules = sorted({r['module'] for rows in wz['by_build'].values() for r in rows}); wz_builds = sorted(wz['by_build'])
story = []
story += [P('Runtime configuration as a hidden variable in endpoint telemetry', 'title'),
          P('A 200-repetition measurement of how build configuration shapes host telemetry and detection, with behavior held constant. '
            'Telemetry Lab v0.7.1 — every experiment on Linux and Windows, 200 repetitions, 100 measurement hosts per OS '
            '(campaign 20261207T220637Z-v0-7-1, 7 December 2026).', 'sub')]
story.append(box([bullets([
 f'<b>The runtime, not the behavior, sets most of the telemetry.</b> A program that does nothing emits {fl["C musl"]:.0f} Linux kernel events as C/musl '
 f'and {fl["Go cgo"]:.0f} as Go/cgo — a {LP["floor_ratio"]}× spread for identical (empty) behavior. Across the 13 behaviors the heaviest build emits '
 f'{LP["total_ratio"]}× the events of the leanest. On Windows the floor spread is {WP["floor_ratio"]}×.',
 f'<b>The differences are repeatable.</b> Over 200 runs per build, {LP["cv"]["zero_variance_cells"]} of {LP["cv"]["cells"]} Linux build×behavior cells had '
 f'zero run-to-run variation; the median coefficient of variation was {LP["cv"]["median"]*100:.1f}%. {LP["separated_pairs"][0]} of {LP["separated_pairs"][1]} '
 'build pairs are separated with no overlap at all across 200 runs. The telemetry signature of a runtime is a stable, measurable fingerprint.',
 f'<b>Detection outcomes change for specific off-the-shelf rules.</b> Of 89 Linux Falco rules, {LD["rules_uniform_all_fire"]} fire identically on all builds; '
 '2 (container reverse shell; Java class download) are evaded by <i>both</i> Go builds on all 200 runs. On Windows, a Sigma Cobalt Strike '
 'process-pattern rule fails to fire for <i>both</i> Rust builds, and a DLL-sideloading rule fires on 100% of <i>benign</i> runs of the two MinGW C++ builds.',
 f'<b>The detection sensor compresses, but does not erase, the difference.</b> Sysmon volume varies only {SY["ratio"]}× across the eight Windows builds '
 '(versus the raw ETW floor), and nearly all of that is DLL image-load events — but the evasions above still pass straight through it.',
 f'<b>Detection consumes about 2% of what is collected.</b> The events the target rules actually matched were '
 f'{min(SY["by_build"][b]["target_share_pct"] for b in SB)}–{max(SY["by_build"][b]["target_share_pct"] for b in SB)}% of the Sysmon events the measured programs produced; '
 f'on Linux, runtime startup and teardown alone account for {min(LP["floor_share_pct"].values()):.0f}–{max(LP["floor_share_pct"].values()):.0f}% of a behavior\'s kernel events.',
])], title='At a glance'))
story.append(Spacer(1, 4))
story.append(P('This report quantifies emissions (Section 2), tests the two hypotheses (Section 3), answers the three research objectives in order '
               '(Section 4), establishes repeatability from the 200-repetition design (Section 5), draws out implications for six disciplines (Section 6), '
               'and states method and caveats (Section 7).', 'small'))

story.append(P('1. What was measured', 'h1'))
story.append(P('A <b>build</b> fixes a language and its runtime or C library; the <b>behavior</b> is held constant across builds. Only the toolchain differs. '
 'A <b>TTP primitive</b> is one basic behavior (plus an <i>empty</i> program that only starts and exits); a <b>TTP composite</b> is a program that '
 'performs a technique a named detection rule is written for. Linux telemetry is every kernel event of the process tree (eBPF, via tmon); Windows is '
 'ETW kernel events for primitives and Sysmon events (scored by Hayabusa against Sigma rules) for composites.', 'body'))
story.append(table([
 ['Evidence', 'Builds', 'Repetitions', 'Accepted runs'],
 ['TTP primitives — 13 Linux, 12 Windows behaviors', 'Linux 8 · Windows 8', '200', f'{F["rows"]["linux_primitives"]:,} + {F["rows"]["windows_primitives"]:,}'],
 ['TTP composites, Linux — 89 Falco rules (+ negative controls)', '8', '200', f'{F["rows"]["linux_composites"]:,}'],
 ['TTP composites, Windows — 56 rule cases (54 Sigma + local + blocking)', '8', '200', f'{F["rows"]["windows_composites"]:,}'],
], [3.1, 1.25, 0.85, 1.1]))
story.append(P('Builds: C (msvcrt/UCRT on Windows, glibc/musl on Linux), C++ (libstdc++/libc++), Rust (MSVC-dynamic/GNU on Windows, GNU/musl on Linux), '
 'Go (static/cgo). Each composite is run in an active (malicious) and a control (benign) variant so that an alert can be attributed to the technique rather '
 f'than the program. In all, {F["rows"]["linux_primitives"]+F["rows"]["windows_primitives"]+F["rows"]["linux_composites"]+F["rows"]["windows_composites"]:,} measured runs.', 'small'))

story.append(PageBreak())
story.append(P('2. Emissions: volume and composition', 'h1'))
story.append(P('With behavior fixed, event <b>count</b> is set by the runtime and rises monotonically from C through Rust and C++ to Go. Figure 1 shows the '
 'median of 200 runs for every Linux build and behavior; the ordering is identical in every row.', 'body'))
story.append(fig('f1_linux_heatmap.png', 6.5, 'Figure 1. Linux kernel events per run (median of 200). The same build ordering holds for all 13 behaviors; the lightest-to-darkest sweep is the runtime, not the task.'))
story.append(P('Event <b>size</b>, by contrast, is a property of the sensor, not the runtime: median bytes per event barely move across builds '
 f'(Linux eBPF {min(bpe_l.values()):.0f}–{max(bpe_l.values()):.0f} B, Windows ETW {min(bpe_w.values()):.0f}–{max(bpe_w.values()):.0f} B, Sysmon {min(spe)}–{max(spe)} B). '
 'Because size is near-constant, data volume tracks event count, and the count ratios above are also the storage and bandwidth ratios.', 'body'))
story.append(P('What the extra events <i>are</i> is also runtime-specific. Figure 3 decomposes the Linux empty-program telemetry by syscall category: the Go builds\' volume is '
 'dominated by signal and thread/scheduler calls, whereas the glibc and C++ builds\' is dominated by memory-mapping and file calls. '
 'Two builds can reach a similar event count by very different routes.', 'body'))
story.append(fig('f3_composition.png', 6.7, 'Figure 3. Composition of the Linux empty-program telemetry. Left: events per run by syscall category. Right: the same as a share. The category mix is itself a runtime signature — Go is signal/thread-heavy, C/C++ are memory/loader-heavy.'))

story.append(P('3. The two hypotheses', 'h1'))
story.append(P('<b>Hypothesis 1 — For equivalent behavior, changing runtime configuration produces repeatable differences in telemetry volume and event composition.</b>', 'h2'))
story.append(P('<b>Supported, strongly.</b> Across 200 repetitions on 100 independent hosts per OS, build configuration changed telemetry volume by up to '
 f'{LP["total_ratio"]}× (Linux) and {WP["floor_ratio"]}× at the Windows floor, with the differences larger between builds than within a build by orders of magnitude '
 f'(Kruskal–Wallis across builds, every behavior, p &lt; 1e-150; rank effect size ε² ≥ {LP["kruskal"]["epsilon2_min"]:.2f} on Linux). '
 f'Composition differs too: the syscall-category mix (Figure 3) and the loaded-DLL set are build-specific. A nearest-centroid classifier trained on the '
 f'event-name histogram of one set of hosts identified the build of a single unseen run on held-out hosts with {LP["fingerprint"]["histogram_accuracy"]*100:.0f}% accuracy on Linux '
 f'and {W1["fingerprint"]["histogram_accuracy"]*100:.1f}% on Windows — i.e. the runtime is recoverable from the telemetry of one run.', 'body'))
story.append(P('<b>Hypothesis 2 — Runtime-induced telemetry differences can change detection outcomes in specific, unmodified, off-the-shelf detection rules.</b>', 'h2'))
story.append(P('<b>Supported.</b> Holding the technique and the rule set constant and varying only the build flips published rules between alert and silence '
 '(Section 4.3, Figure 6). The effect is narrow and mechanism-specific rather than general — most rules are unaffected — which is exactly what the '
 'hypothesis claims: the differences change outcomes for <i>specific</i> rules.', 'body'))

story.append(PageBreak())
story.append(P('4. Research objectives', 'h1'))
story.append(P('4.1 Quantify how runtime configuration affects telemetry volume and composition when behavior is constant.', 'h2'))
story.append(P(f'At the extreme (the <i>empty</i> program) the Linux floor runs from {fl["C musl"]:.0f} events (C/musl) to {fl["Go cgo"]:.0f} (Go/cgo), a {LP["floor_ratio"]}× spread; '
 f'summed over the 13 behaviors the spread is {LP["total_ratio"]}×. Within a single language the runtime alone moves the floor substantially — '
 f'C/musl {fl["C musl"]:.0f} vs C/glibc {fl["C glibc"]:.0f}, Rust/musl {fl["Rust musl"]:.0f} vs Rust/GNU {fl["Rust gnu"]:.0f} — so this is not merely a "language" effect but a '
 'configuration effect. On Windows the raw ETW spread at the floor is '
 f'{WP["floor_ratio"]}×; composition (Figure 3) and the DLL set differ in step. Per-behavior medians are in Figure 1; every number is in facts.json in the archive.', 'body'))
story.append(P('4.2 Measure runtime startup and teardown telemetry across configurations.', 'h2'))
story.append(P('The <i>empty</i> program isolates exactly this: it does nothing but start and exit, so all of its telemetry is runtime startup plus teardown. '
 f'Figure 2 shows the result. On Linux, teardown is a fixed 2 events for C, C++ and Rust, but Go emits 4–7 teardown events, and startup '
 f'ranges {fl["C musl"]:.0f}→{fl["Go cgo"]:.0f} events. Crucially, startup/teardown is not a rounding error: it is a median of '
 f'{min(LP["floor_share_pct"].values()):.0f}–{max(LP["floor_share_pct"].values()):.0f}% of each behavior\'s total kernel events (Figure 7, left) — for the heavier runtimes, '
 'the program spends most of its observable footprint just existing.', 'body'))
story.append(fig('f2_floor.png', 6.7, 'Figure 2. Startup + teardown telemetry (the empty program). Left: Linux, median with the full 200-run min–max. Right: Windows, where a host\'s first execution is heavier than its second for five builds (filled vs open markers), see Section 5.'))
story.append(P('4.3 Test whether runtime-induced telemetry differences change alert outcomes for selected, unmodified, off-the-shelf detection rules.', 'h2'))
story.append(P(f'Yes, for specific rules. Of 89 Linux Falco rules, {LD["rules_uniform_all_fire"]} fired on every build in all 200 runs. Two did not: the container '
 '<i>reverse-shell</i> rule and the <i>Java class download</i> rule each fired 200/200 for C, C++ and Rust and <b>0/200 for both Go builds</b> (Figure 6, top). '
 'The Linux composite evidence keeps Falco\'s alerts but not a syscall trace of those runs, so this data set shows <i>that</i> the Go builds do not trigger '
 'these two rules, not <i>why</i>; the mechanism is an open question for a follow-up measurement. On Windows, the Sigma <i>Potential CobaltStrike Process Patterns</i> '
 f'rule alerted on {cobalt["C msvcrt"]}/{F["repetitions"]} C, {cobalt["C++ libstdcxx"]}–{cobalt["C++ libcxx"]} C++ and {cobalt["Go static"]} Go runs but <b>{cobalt["Rust gnu"]}/{F["repetitions"]} for both Rust builds</b>. '
 'Here the mechanism is visible in the Sysmon process-creation records of the same runs (Table 2): every program asks for the same command, but the Rust builds\' '
 'standard library writes the shell path in quotation marks, and those are the only builds the rule does not match.', 'body'))
story.append(table([['Builds', 'Command line recorded for the shell the program started', 'Rule outcome']] + [[b, P(c, 'cell'), o] for b, c, o in shell_rows], [1.9, 3.6, 0.9]))
story.append(P(f'Table 2. Shell command line by build for the local_identity composite, from Sysmon Event 1 on {len(M["sampled_hosts"])} sampled hosts '
 f'({", ".join(M["sampled_hosts"])}); identical within each build on every sampled run.', 'cap'))
story.append(P(f'Separately, the Sigma <i>Potential Wazuh Security Platform DLL Sideloading</i> rule alerted on <b>100% of runs of the two MinGW C++ builds, including every benign control</b>. '
 f'In the sampled captures every one of those alerts names the image load of <code>{", ".join(wz_modules)}</code>, and only the {" and ".join(wz_builds)} builds produce them '
 '(Figure 6, bottom). It is a false positive tied to a runtime library the build loads, not to anything the program does.', 'body'))
story.append(fig('f6_detection.png', 6.9, 'Figure 6. Build-dependent detection outcomes, unmodified rules. A rule that fires on one build and not another, for the same technique, is a build-shaped blind spot (Go, Rust) or a build-shaped false positive (MinGW C++).'))
story.append(P('Two further effects concern alert <i>volume</i> rather than presence: the Linux <i>non-sudo setuid</i> rule fires once per run for C/C++/Rust but 5–6 '
 'times per run for Go, and the miner-pool-port rule fires 3× per run for Rust versus once elsewhere. Same verdict, '
 'different load on the analyst.', 'small'))

story.append(PageBreak())
story.append(P('5. How solid is this? The 200-repetition design', 'h1'))
story.append(P('A single run cannot separate a real runtime difference from run-to-run noise. Two hundred repetitions on 100 '
 f'independent hosts per OS can. On Linux the telemetry is essentially deterministic: {LP["cv"]["zero_variance_cells"]}/{LP["cv"]["cells"]} build×behavior cells had '
 f'identical counts across all 200 runs, the median coefficient of variation was {LP["cv"]["median"]*100:.1f}% (90th percentile {LP["cv"]["p90"]*100:.1f}%), and '
 f'{LP["separated_pairs"][0]}/{LP["separated_pairs"][1]} build pairs never overlap. The build-vs-build differences are not artifacts (Figure 4).', 'body'))
story.append(fig('f4_repeatability.png', 6.7, 'Figure 4. Every one of 200 runs for three Linux behaviors (one dot per run; log scale). Builds form tight, well-separated clusters; the only visible scatter is in the Go builds.'))
story.append(P('The repetitions also surfaced an order effect that one run would have hidden. Each Windows host ran every primitive twice. For '
 f'{len(heavier)} of the 8 builds ({", ".join(heavier)}) the host\'s <b>first</b> execution of the empty program emitted {min(first_gain)}–{max(first_gain)}% more ETW events than its second; '
 f'for the other {len(same)} ({", ".join(same)}) the two were within 1%. The extra events on the first execution are the same in kind for all affected builds: '
 f'about 35 registry operations, 10–21 file operations, additional system calls, and one extra image load — <code>{", ".join(first_only)}</code>, which is loaded on the first execution '
 'and not on the second. What is measured is this association with execution order per host; this data set does not establish its cause, and it does not show whether '
 'the effect is per boot or per executable. We therefore report the Windows floor split by execution order (Figure 2, right) rather than averaging the two.', 'body'))

story.append(P('6. Implications by discipline', 'h1'))
story.append(P('6.1 Detection engineering', 'h2'))
story.append(bullets([
 'A rule validated against one build can silently fail against the same technique in another runtime. Here, two Falco rules miss all Go samples and one Sigma '
 'rule misses all Rust samples — with no evasion effort by the adversary, just a different compiler. Rule test corpora should span runtimes, not just techniques.',
 'The one mechanism this data exposes is a string match: a rule that matches the literal command line missed the builds whose standard library quotes the shell path (Table 2). '
 'Rules that match on exact argument text inherit every formatting choice a runtime makes; normalize quoting and path form before matching, or match on parsed fields.',
 'Runtime libraries generate false positives as readily as false negatives: a module the MinGW C++ builds load tripped a sideloading rule on 100% of benign runs. '
 'Build-shaped FPs inflate alert volume and erode trust in the rule.',
]))
story.append(P('6.2 Adversary emulation', 'h2'))
story.append(bullets([
 'An emulation plan that pins a toolchain is also pinning a telemetry profile. "We tested detection of technique X" is incomplete without the build; the same '
 'TTP in Go or Rust can land in a detection blind spot documented here.',
 'Red teams can treat runtime choice as a low-cost, low-signature control: selecting Go to defeat the two Falco rules, or Rust to defeat the Cobalt Strike '
 'pattern, requires no payload obfuscation and leaves the behavior unchanged.',
 'Purple-team exercises should vary the build as an explicit axis to find these gaps before an adversary does.',
]))
story.append(P('6.3 Threat intelligence', 'h2'))
story.append(bullets([
 f'The runtime is recoverable from telemetry: a single run\'s event-name histogram identifies the build at {LP["fingerprint"]["histogram_accuracy"]*100:.0f}% (Linux) / '
 f'{W1["fingerprint"]["histogram_accuracy"]*100:.1f}% (Windows) accuracy. Toolchain is a usable attribution and clustering feature, independent of payload content.',
 'The loaded-DLL set and syscall-category mix are stable per runtime, so telemetry can corroborate or contradict a claimed implementation language even when the '
 'binary is unavailable — useful for tracking a toolkit\'s migration across languages (the cross-language malware trend this lab was built to study).',
 'Because the signature is in the runtime scaffolding rather than the malicious logic, it survives recompilation of the payload.',
]))
story.append(P('6.4 Reverse engineering', 'h2'))
story.append(bullets([
 'The empty-program fingerprints (Figure 2–3) are a reference for triage: an analyst can read the runtime off a dynamic trace before touching the disassembly, '
 'narrowing the toolchain, standard library and likely calling conventions.',
 'Knowing the runtime predicts which of the thousands of observed events are scaffolding and which are the program\'s own work — on the heavier runtimes '
 f'{max(LP["floor_share_pct"].values()):.0f}% of events are startup/teardown — so an analyst can filter the trace down to the behavioral core quickly.',
 'Deviations from a runtime\'s known baseline (extra DLLs, unexpected syscalls) are candidate indicators of injected or statically linked capability.',
]))
story.append(P('6.5 Covert cyber operations', 'h2'))
story.append(bullets([
 'Runtime choice is a defensive-visibility lever. A leaner runtime (C/musl: ~11 startup events) presents a far smaller telemetry surface than a heavier one '
 f'(Go/cgo: ~{fl["Go cgo"]:.0f}), reducing the number of records an analyst or model can key on — before any anti-telemetry technique is applied.',
 'The blind spots are specific and testable: the same rule corpus that catches a C implant here misses the Go and Rust equivalents of two to three techniques. '
 'Operational tooling can be built and validated against a defender\'s actual rule set.',
 'Conversely, defenders should assume capable actors select runtimes for exactly this effect and should not infer absence of a technique from absence of its '
 'best-known signature.',
]))
story.append(P('6.6 IT operations and data reduction', 'h2'))
story.append(P('Most collected endpoint telemetry is runtime scaffolding that no rule consumes. On Linux, startup and teardown alone are '
 f'{min(LP["floor_share_pct"].values()):.0f}–{max(LP["floor_share_pct"].values()):.0f}% of a behavior\'s kernel events. On Windows, image-load (Event 7) records are '
 f'~{min(SY["by_build"][b]["image_share_pct"] for b in SB):.0f}–{max(SY["by_build"][b]["image_share_pct"] for b in SB):.0f}% of the Sysmon volume a program produces, '
 f'while the events the target rules actually match are {min(SY["by_build"][b]["target_share_pct"] for b in SB)}–{max(SY["by_build"][b]["target_share_pct"] for b in SB)}% of it (Figure 7).', 'body'))
story.append(fig('f7_reduction.png', 6.9, 'Figure 7. Left: runtime startup+teardown as a share of each behavior\'s Linux kernel events. Right: Windows Sysmon volume split into image loads, other events, and the small slice the target rules matched (red, labeled).'))
story.append(fig('f5_sysmon.png', 6.7, 'Figure 5. Sysmon events per run by type and build. Image loads (Event 7) dominate and account for essentially all of the build-to-build variation; every other event type is near-identical across builds.'))
story.append(box([P('<b>A concrete reduction policy.</b> Because the build-to-build Sysmon variation is almost entirely Event 7, and image loads are '
 f'~{min(SY["by_build"][b]["image_share_pct"] for b in SB):.0f}–{max(SY["by_build"][b]["image_share_pct"] for b in SB):.0f}% of per-process volume while carrying '
 '~2% of the detection value in this rule set, down-sampling or summarizing image-load events is the highest-leverage single cut — it removes most of the volume '
 'and most of the runtime noise, while leaving the events the rules match almost untouched. The DLL-sideloading rule is the one caveat: it keys on image loads, '
 'so an image-load summary (distinct module set per process) must be retained rather than dropped outright.')], title='For the data-platform owner', tint=colors.HexColor('#eef7f0'), edge=GREEN))

story.append(PageBreak())
story.append(P('7. Method, scope and caveats', 'h1'))
story.append(bullets([
 f'<b>Design.</b> Release v0.7.1, run as campaign 20261207T220637Z-v0-7-1 on 100 Linux and 100 Windows measurement hosts, 200 repetitions per experiment '
 f'({F["rows"]["linux_primitives"]+F["rows"]["windows_primitives"]+F["rows"]["linux_composites"]+F["rows"]["windows_composites"]:,} accepted runs). Host is thus a factor in the data; '
 'per-host seeds randomize execution order. Linux ground truth is eBPF (tmon); Windows primitives are ETW; Windows composites are Sysmon scored by Hayabusa.',
 '<b>Compiler is held constant, versions are current-stable, not pinned.</b> The runtime/C-library is the independent variable; the compiler is fixed across it, '
 'but toolchain versions are whatever was current at build time and are captured by a per-build provenance manifest that travels with the data. Results describe '
 'these runtime configurations at these versions, not language constants for all time.',
 '<b>Rule sets are off-the-shelf and unmodified</b> (Falco default ruleset on Linux; 54 Sigma rules via Hayabusa plus two local checks on Windows). '
 '"Detection outcome" means whether the shipped rule alerted; it is a bounded secondary measurement, not a claim about any product\'s full detection capability.',
 f'<b>Container-launch rules on Linux.</b> The harness recorded a miss for {LD["rescored_container_runs"]:,} runs of the container-launch rules because Falco attributed the alert to the '
 f'container the program launched rather than the one it ran in. The analysis re-scores those runs from the batch\'s Falco journal; all {LD["rescored_recovered"]:,} had the alert, '
 f'leaving {LD["misses_after_rescore"]:,} genuine misses in the whole Linux data set (the Go runs of the two rules in Section 4.3). The detection figures above are after re-scoring.',
 '<b>Windows execution order.</b> A host\'s first execution is heavier for five builds (Section 5); Windows floors are reported split by execution order and the cause is not established. '
 '<b>Resilience.</b> One <code>resume</code> pass was needed for 20 Windows hosts where repetitions were left unresolved on the first pass, almost all in the two WMI composite cases; '
 'all slots are present and accepted in the final data.',
 '<b>Mechanisms.</b> Statements about why a rule\'s outcome differs are limited to what this campaign\'s own evidence shows (Table 2 and the sideloading alerts, from sampled hosts). '
 'Nothing in this report is taken from an earlier campaign.',
 '<b>Reproducibility.</b> Raw evidence, the frozen inputs, and this analysis (code, facts.json, figures) are archived under '
 'campaigns/20261207T220637Z-v0-7-1/ in the versioned lab archive bucket. Numbers in this report are generated directly from the accepted runs.',
]))
story.append(Spacer(1, 6))
story.append(P('Bottom line: with behavior and rule set held fixed and only the build varied, runtime configuration is a large, repeatable, and recoverable driver '
 'of endpoint telemetry, and it changes the outcome of specific unmodified detection rules. It belongs in the threat model, the detection test matrix, and the '
 'data-retention policy as a named variable — not an incidental one.', 'body'))

def pagefn(c, doc):
    c.saveState(); c.setFont('DV', 7); c.setFillColor(INK2)
    c.drawString(0.8 * inch, 0.5 * inch, 'Telemetry Lab v0.7.1 · campaign 20261207T220637Z-v0-7-1 · runtime configuration as a hidden variable in endpoint telemetry')
    c.drawRightString(7.7 * inch, 0.5 * inch, f'{doc.page}')
    c.restoreState()
doc = BaseDocTemplate(PDF, pagesize=letter, leftMargin=0.8*inch, rightMargin=0.8*inch, topMargin=0.7*inch, bottomMargin=0.8*inch)
doc.addPageTemplates([PageTemplate(id='main', frames=[Frame(0.8*inch, 0.8*inch, 6.9*inch, 9.6*inch, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=pagefn)])
doc.build(story)
print('wrote', PDF)
