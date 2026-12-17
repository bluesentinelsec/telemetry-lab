"""Render the verified campaign's descriptive report. Usage: paper.py OUT PDF"""
from hashlib import sha256
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

ROOT = Path(sys.argv[1])
facts = json.loads((ROOT / 'facts.json').read_text())
campaign = facts['campaign']
linux, windows = facts['linux_primitives'], facts['windows_primitives']
falco, sigma = facts['linux_detection'], facts['windows_detection']
sample = json.loads((ROOT / 'mechanisms.json').read_text())
figures = json.loads((ROOT / 'fig' / 'index.json').read_text())
if sample['campaign_id'] != campaign['id'] or figures['manifest_sha256'] != campaign['manifest_sha256']:
    raise ValueError('Report inputs came from different campaigns')
font_dir = Path(matplotlib.get_data_path()) / 'fonts/ttf'
for name, file in [('Regular', 'DejaVuSans'), ('Bold', 'DejaVuSans-Bold'), ('Mono', 'DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(name, str(font_dir / (file + '.ttf'))))

ink, muted, blue, pale = ('#132D40', '#476176', '#1263A1', '#EFF5FA')
width = 510
story = []


def text(value, size=10, font='Regular', color=ink, gap=8):
    style = ParagraphStyle('text', fontName=font, fontSize=size, leading=size*1.42,
                           textColor=colors.HexColor(color), spaceAfter=gap)
    story.append(Paragraph(escape(str(value)), style))


def heading(section, title):
    if story:
        story.append(PageBreak())
    text(section.upper(), 9, 'Bold', blue, 4)
    text(title, 20, 'Bold', gap=14)


def table(rows, widths):
    style = [('BACKGROUND', (0, 0), (-1, 0), ink), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
             ('FONTNAME', (0, 0), (-1, 0), 'Bold'), ('FONTNAME', (0, 1), (-1, -1), 'Regular'),
             ('FONTSIZE', (0, 0), (-1, -1), 8.5), ('TEXTCOLOR', (0, 1), (-1, -1), ink),
             ('ROWBACKGROUNDS', (0, 1), (-1, -1), [pale, colors.white]),
             ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
             ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]
    story.extend([Table(rows, colWidths=widths, style=style, repeatRows=1), Spacer(1, 12)])


def figure(file, height=235):
    path = ROOT / 'fig' / file
    if sha256(path.read_bytes()).hexdigest() != figures['figures'][file]:
        raise ValueError(f'Figure digest mismatch for {file}')
    image = Image(str(path))
    scale = min(width / image.imageWidth, height / image.imageHeight)
    image.drawWidth = image.imageWidth * scale
    image.drawHeight = image.imageHeight * scale
    story.extend([image, Spacer(1, 10)])


def frame(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(ink)
    canvas.setFont('Bold', 9)
    canvas.drawString(51, 755, 'TELEMETRY LAB')
    canvas.setFillColor(muted)
    canvas.setFont('Regular', 8)
    canvas.drawRightString(561, 755, campaign['id'])
    canvas.setStrokeColor(blue)
    canvas.line(51, 746, 561, 746)
    canvas.drawString(51, 30, f"Campaign created {campaign['created']}")
    canvas.drawRightString(561, 30, f'{doc.page:02}')
    canvas.restoreState()


heading('Campaign summary', 'Build configuration and endpoint telemetry')
text('The experiment holds requested behavior constant and compares telemetry and detection '
     'outcomes across runtime and library configurations. Each OS uses its own collector and rule set.')
text(f"Campaign {campaign['id']}", 11, 'Bold', blue)
versions = campaign['versions']
source = campaign['source']
if source.get('release'):
    text(f"Release {source['release']}")
text(f"Linux bundle {versions['linux']}   /   Windows bundle {versions['windows']}")
text(f"{facts['repetitions']} repetitions per measurement cell", 12, 'Bold')
rows = [['Platform', 'Hosts', 'Builds', 'Primitive runs', 'Composite runs', 'Total']]
for os, primitives in [('linux', linux), ('windows', windows)]:
    p, c = facts['rows'][os + '_primitives'], facts['rows'][os + '_composites']
    rows.append([os.title(), facts['hosts'][os], len(primitives['builds']), f'{p:,}', f'{c:,}', f'{p+c:,}'])
table(rows, [90, 52, 52, 107, 123, 86])
text(f"{sum(facts['rows'].values()):,} accepted measurements agree with the campaign plan and host receipts. "
     "Composite totals include controls. A valid miss counts as a measurement.")
figure('f2_floor.png', 222)
text(f"The largest median empty-program event count was {linux['floor_ratio']}× the smallest on Linux "
     f"and {windows['floor_ratio']}× on Windows. Each ratio compares builds within one OS.")
text('These are descriptive observations. A small validation run checks the pipeline and cannot establish '
     'the repeatability of a larger study.', 9, color=muted)

heading('Primitive telemetry', 'Volume and composition')
text('Each cell shows the median event count for a single build and requested behavior. '
     'The empty program captures startup and teardown without a requested workload.')
figure('f1_linux_heatmap.png', 292)
figure('f3_composition.png', 218)
text('Event counts include runtime activity. A difference between builds alone does not identify its cause. '
     'The accompanying facts file contains per-case medians and ranges for both platforms.', 9, color=muted)

heading('Variation across runs', 'Repeatability and host coverage')
figure('f4_repeatability.png', 215)
text('The coefficient of variation (CV) describes the event count spread within a case and build. '
     'The intraclass correlation (ICC) uses the first two local repetitions on hosts with both measurements.')
rows = [['Platform', 'Paired hosts', 'Median CV', 'Median ICC', 'Held-out runs', 'Accuracy']]
for os, block in [('linux', linux), ('windows', windows)]:
    fp = block['fingerprint']
    cv = block['cv']
    icc = block['icc_median']
    rows.append([os.title(), facts['paired_hosts'][os], f"{cv['median']:.2%}" if cv else '—',
                 f'{icc:.3f}' if icc is not None else '—', fp['test_runs'] if fp else '—',
                 f"{fp['histogram_accuracy']:.2%}" if fp else '—'])
table(rows, [80, 83, 80, 78, 103, 86])
text('Accuracy measures how often an event-name histogram identifies the build on held-out hosts. '
     'Alternating hosts in sorted order form the training and test sets. A single host cannot support this comparison.')
text('A dash marks an unavailable statistic. CV requires repeated observations. ICC needs at least '
     'two paired hosts and nonzero variance. Pair comparisons exclude hosts without a second local repetition.', 9, color=muted)
if facts['windows_first_run_effect']:
    text('Windows empty program by local repetition', 11, 'Bold', blue)
    pairs = list(facts['windows_first_run_effect'].items())
    table([['Build', 'First', 'Second', 'Build', 'First', 'Second']] +
          [[v for b, x in pairs[i:i+2] for v in (b, x['first'], x['second'])] for i in range(0, len(pairs), 2)],
          [121, 64, 70, 121, 64, 70])
else:
    text('No Windows host contributed two repetitions. The within-host comparison is unavailable.', 10, 'Bold', blue)

heading('Composite measurements', 'Target detection outcomes')
text('Each active run requests the behavior associated with a target rule. Controls start the program '
     'without requesting that behavior. Counts below describe the target rule for each case.')
table([['Detector', 'Cases', 'Active runs', 'Controls', 'Always alerted¹', 'Varied by build²'],
       ['Falco', falco['rules'], falco['active_runs'], falco['control_runs'], falco['rules_uniform_all_fire'], len(falco['differing_rules'])],
       ['Sigma', sigma['rules'], sigma['active_runs'], sigma['control_runs'], sigma['rules_uniform_all_alert'], len(sigma['differing'])]],
      [75, 55, 78, 73, 113, 116])
text('¹ Cases with alerts in every active run on every build.   ² Cases with unequal active alert counts across builds. '
     'Other cases can have equal counts with misses.', 8, color=muted)
figure('f6_detection.png', 302)
text(f"Falco recorded {falco['recorded_misses']} active misses. Review of container journals recovered "
     f"{falco['rescored_recovered']} of them. The chart includes those recoveries. "
     f"Falco recorded {falco['control_target_fired']} target alerts in controls.")
text(f"Windows had {sigma['control_non_pass']} controls without a passing outcome. "
     f"Sampled Sysmon records from {len(sample['sampled_hosts'])} Windows hosts are summarized separately in mechanisms.json.")
text('A difference in observed alert counts is a reason to inspect the traces. It does not establish '
     'a causal mechanism or statistical significance.', 9, color=muted)

heading('Windows telemetry', 'Sysmon volume and event shares')
text('The standard Windows profile attributes Sysmon events by process GUID. The local and blocking '
     'profiles contribute detection outcomes only.')
figure('f5_sysmon.png', 218)
figure('f7_reduction.png', 246)
text('The Linux ratio compares medians from separate runs. It estimates the size of the baseline '
     'relative to a behavior. On Windows the target share counts records matched by the target rule. '
     'These shares alone cannot establish which events can safely be discarded.', 9, color=muted)

heading('Reproducibility', 'Campaign provenance')
for label, value in [('Campaign', campaign['id']), ('Created', campaign['created']),
                     ('Verified', campaign['verified']), ('Randomization seed', campaign['seed']),
                     ('Controller commit', campaign['controller_commit'] or 'Unavailable'),
                     ('Manifest SHA-256', campaign['manifest_sha256']),
                     ('Linux bundle SHA-256', campaign['bundle_sha256']['linux']),
                     ('Windows bundle SHA-256', campaign['bundle_sha256']['windows'])]:
    text(label, 9, 'Bold', blue, 1)
    text(value, 9, 'Mono', gap=6)
if source.get('ci_runs'):
    text('Component builds from GitHub Actions', 11, 'Bold', blue)
    table([['Workflow', 'Branch', 'Run ID']] +
          [[key, source['ci_run_branches'][key], str(run)] for key, run in sorted(source['ci_runs'].items())],
          [154, 220, 136])
text('The archive retains campaign.json, the verified index, frozen inputs, raw measurements and '
     'analysis code. See facts.json for statistics by build and case.', 9, color=muted)

doc = SimpleDocTemplate(sys.argv[2], pagesize=letter, leftMargin=45, rightMargin=45,
                        topMargin=56, bottomMargin=47, title=f"Telemetry Lab | {campaign['id']}",
                        author='Telemetry Lab')
doc.build(story, onFirstPage=frame, onLaterPages=frame)
