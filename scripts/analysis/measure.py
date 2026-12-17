"""Stage 1 of the campaign analysis: one summary row per accepted run, read from a campaign archive in S3.

Runs on an analysis host in AWS (see analysis_host.py); the raw evidence never leaves AWS.
usage: measure.py <campaign s3 uri> <out dir> [host filter regex] [workers]

Writes <out>/{lp,lc,wp,wc}/<host>.jsonl: Linux/Windows primitives (p) and composites (c).
"""
import json, csv, collections as co, sys, os, re, subprocess, tarfile, tempfile, shutil, glob, traceback
from pathlib import Path
from multiprocessing import Pool
BUCKET = PFX = None; OUT = Path('.'); TMP = os.environ.get('ANALYSIS_TMP', '/data/tmp')
csv.field_size_limit(10**9)
SYSCAT = {}
for cat, names in {
    'memory': 'brk mmap munmap mprotect madvise mremap mlock munlock membarrier',
    'signals': 'rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack kill tgkill tkill',
    'threads & scheduling': 'futex clone clone3 set_robust_list rseq set_tid_address sched_getaffinity sched_yield nanosleep clock_nanosleep gettid arch_prctl prctl getpid getppid',
    'file & fs': 'open openat openat2 read pread64 readv write pwrite64 writev close close_range fstat newfstatat statx lstat stat lseek getdents64 getdents access faccessat faccessat2 readlink readlinkat fcntl ioctl dup dup2 dup3 pipe pipe2 unlink unlinkat mkdir mkdirat rename renameat2 getcwd chdir fsync fdatasync ftruncate',
    'network': 'socket connect bind listen accept accept4 sendto recvfrom sendmsg recvmsg sendmmsg recvmmsg getsockopt setsockopt getsockname getpeername shutdown socketpair poll ppoll epoll_create1 epoll_ctl epoll_wait epoll_pwait select pselect6 eventfd2',
    'process': 'execve execveat exit exit_group wait4 waitid vfork fork',
    'resources & info': 'getrandom prlimit64 getrlimit setrlimit uname sysinfo getuid geteuid getgid getegid capget times clock_gettime gettimeofday getrusage',
}.items():
    for n in names.split(): SYSCAT[n] = cat

def sh(*a):
    import time
    for i in range(8):
        r = subprocess.run(a, capture_output=True)
        if r.returncode == 0: return r.stdout
        time.sleep(2 + 3 * i)
    raise RuntimeError(f'{a}: {r.stderr[-300:]}')
def fetch(key, dst): sh('aws', 's3', 'cp', '--only-show-errors', f's3://{BUCKET}/{key}', dst)
def keys(prefix):
    out = sh('aws', 's3api', 'list-objects-v2', '--bucket', BUCKET, '--prefix', prefix, '--query', 'Contents[].Key', '--output', 'json')
    return json.loads(out) or []

def primitives(host, osname, tmp):
    tgz = f'{tmp}/p.tgz'; fetch(f'{PFX}/{host["path"]}/primitives/raw.tgz', tgz)
    acc = {}; tel = {}
    with tarfile.open(tgz) as t:
        for m in t:
            if m.name.endswith('primitives/accepted.jsonl'):
                for l in t.extractfile(m).read().decode('utf-8-sig').splitlines():
                    if l.strip(): a = json.loads(l); acc[a['attempt_id']] = a
            elif m.name.endswith('/telemetry.jsonl') and '/accepted/' in m.name:
                tel[m.name.split('/')[-2]] = t.extractfile(m).read()
    rows = []
    for aid, a in acc.items():
        n = b = 0; types = co.Counter(); names = co.Counter(); tb = co.Counter(); t0 = t1 = None; td = None; seq = []
        for line in tel[aid].splitlines():
            if not line.strip(): continue
            e = json.loads(line.decode('utf-8-sig') if line[:3] == b'\xef\xbb\xbf' else line)
            if e.get('record') != 'event': continue
            n += 1; b += len(line) + 1
            if osname == 'linux':
                ty = SYSCAT.get(e.get('syscall'), 'other syscalls') if e.get('kind') == 'syscall' else 'process (exec/exit)'
                nm = e.get('syscall') or e.get('kind'); ts = e.get('ts_ns', 0) / 1e6
                if td is None and nm == 'exit_group': td = n
            else:
                ty = e.get('kind', '?'); nm = e.get('name') or e.get('syscall') or e.get('kind'); ts = e.get('time_msec', 0)
                if ty == 'image': nm = 'image:' + str(e.get('image', '')).split('\\')[-1].lower()
            types[ty] += 1; tb[ty] += len(line) + 1; names[nm] += 1
            t0 = ts if t0 is None else min(t0, ts); t1 = ts if t1 is None else max(t1, ts)
            if a['case'] == 'empty' and a['repetition'] == 1: seq.append(nm)
        rows.append(dict(os=osname, host=host['id'], rep=a['repetition'], attempt=a.get('attempt_number'), config=a['config'], case=a['case'], events=n, bytes=b,
                         types=dict(types), type_bytes=dict(tb), names=dict(names), span_ms=(t1 - t0) if n else 0,
                         teardown=(n - td + 1) if td else None, seq=seq or None))
    return rows

DEPLOY = {'privileged_container_launch', 'capable_container_launch', 'sensitive_mount_container_launch', 'disallowed_container_launch', 'root_container_launch'}
def ns(t):
    import datetime as dt
    d, f = t.rstrip('Z').split('.')
    return int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp()) * 10**9 + int(f.ljust(9, '0')[:9])

def linux_composites(host, tmp):
    tgz = f'{tmp}/c.tgz'; fetch(f'{PFX}/{host["path"]}/composites/raw.tgz', tgz)
    acc = []; alerts = {}; journals = {}
    with tarfile.open(tgz) as t:
        for m in t:
            if m.name.endswith('composites/accepted.jsonl'):
                acc = [json.loads(l) for l in t.extractfile(m).read().decode().splitlines() if l.strip()]
            elif m.name.endswith('/measurement/alerts.json') and '/accepted/' in m.name:
                alerts[m.name.split('/')[-3]] = t.extractfile(m).read()
            elif m.name.endswith('/journal.jsonl') and '/batches/' in m.name:
                journals['batches/' + m.name.split('/')[-2]] = [json.loads(l) for l in t.extractfile(m).read().decode(errors='replace').splitlines() if l.startswith('{')]
    bybatch = co.defaultdict(list)
    for a in acc:
        if a['measurement'].get('batch'): bybatch[a['measurement']['batch']].append(a)
    rows = []
    for a in acc:
        m = a['measurement']; resc = None
        if a['mode'] == 'active' and not m.get('target_fired') and a['case'] in DEPLOY and m.get('batch'):
            s0 = m['started_ns']; mates = bybatch[m['batch']]
            measured = {x['measurement']['container_id'][:12] for x in mates if x['measurement'].get('container_id')}
            later = [x['measurement']['started_ns'] for x in mates if x['measurement'].get('started_ns', 0) > s0]
            end = min(later) if later else 2**64
            resc = any(e.get('rule') == m.get('target_rule') and s0 <= ns(e['time']) < end
                       and (e.get('output_fields', {}).get('container.id') or '')[:12] not in measured for e in journals.get(m['batch'], []) if e.get('time'))
        try: al = json.loads(alerts.get(a['attempt_id'], b'[]'))
        except Exception: al = []
        rows.append(dict(host=host['id'], rep=a['repetition'], attempt=a.get('attempt_number'), config=a['config'], case=a['case'], mode=a['mode'],
                         target_rule=m.get('target_rule'), fired=m.get('target_fired'), rescored=resc, batch=m.get('batch'), valid=m.get('valid'), behavior_ok=m.get('behavior_ok'),
                         matched=m.get('matched_rules') or [], alerts=len(al), rules=sorted({str(x.get('rule')) for x in al}),
                         n_target=sum(x.get('rule') == m.get('target_rule') for x in al),
                         alert_bytes=sum(len(json.dumps(x, separators=(',', ':')).encode()) for x in al),
                         duration_ms=((m.get('ended_ns') or 0) - (m.get('started_ns') or 0)) / 1e6))
    return rows

def compact(e): return len(json.dumps({'event_id': e['event_id'], 'fields': e['fields']}, separators=(',', ':')).encode())
def capnum(p): return int(p.rsplit('-', 1)[1])

def windows_composites(host, tmp):
    dll = co.defaultdict(co.Counter)
    ks = [k for k in keys(f'{PFX}/{host["path"]}/composites/') if k.endswith('.tar.gz')]
    slots = {}
    for k in sorted(ks, key=lambda k: ('recovery' in k, k)):
        m = re.search(r'/profiles/([^/]+)/measurements/(?:([^/]+)/)?rep-(\d+)/([^/]+)$', k)
        if not m: continue
        profile, _, rep, fname = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        d = f'{tmp}/w'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        fetch(k, f'{tmp}/w.tgz')
        subprocess.run(['tar', 'xzf', f'{tmp}/w.tgz', '-C', d, '--wildcards', '*/qualification.json', '*/events.json', '*/alerts.csv', '*/accepted-rows.json'], capture_output=True)
        if profile in ('local', 'blocking'):  # different capture layout: outcomes only
            for f in glob.glob(f'{d}/**/accepted-rows.json', recursive=True):
                for at in json.load(open(f, encoding='utf-8-sig')).get('attempts') or []:
                    key = (profile, at['runtime'], rep, at['case_id'], at['mode'])
                    if at.get('valid') and key not in slots:
                        slots[key] = dict(host=host['id'], rep=rep, profile=profile, build=at['runtime'], case=at['case_id'], mode=at['mode'], outcome=at['outcome'],
                                          rule_id=at.get('rule_id'), capture=None, recovery='recovery' in fname, events=None)
            continue
        for cap in sorted(glob.glob(f'{d}/**/capture-*', recursive=True), key=capnum):
            if not os.path.exists(cap + '/qualification.json') or not os.path.exists(cap + '/events.json'): continue
            try:
                q = json.load(open(cap + '/qualification.json', encoding='utf-8-sig'))
                ev = json.load(open(cap + '/events.json', encoding='utf-8-sig'))
            except Exception: continue
            byguid = co.defaultdict(list)
            for e in ev:
                f = e['fields']
                for kk in ('ProcessGuid', 'SourceProcessGUID', 'SourceProcessGuid'):
                    if f.get(kk): byguid[f[kk].strip('{}').upper()].append(e)
            rid_rules = co.defaultdict(list)
            if os.path.exists(cap + '/alerts.csv'):
                for al in csv.DictReader(open(cap + '/alerts.csv', encoding='utf-8-sig')): rid_rules[str(al['RecordID'])].append((al['RuleID'], al['RuleTitle'], al['Level']))
            for at in q.get('attempts') or []:
                if not at.get('valid'): continue
                key = (profile, at['runtime'], rep, at['case_id'], at['mode'])
                if key in slots: continue
                guids = {g.strip('{}').upper() for g in at.get('process_guids') or []}
                seen = {}
                for g in guids:
                    for e in byguid.get(g, []): seen[e['record_id']] = e
                evs = list(seen.values()); ids = co.Counter(e['event_id'] for e in evs); idb = co.Counter()
                for e in evs: idb[e['event_id']] += compact(e)
                img = sorted({e['fields'].get('ImageLoaded', '').split('\\')[-1].lower() for e in evs if e['event_id'] == 7})
                if at['mode'] == 'active' and profile == 'standard':
                    for i in img: dll[at['runtime']][i] += 1
                rules = [r for e in evs for r in rid_rules.get(str(e['record_id']), [])]
                tgt = set(map(str, at.get('target_record_ids') or []))
                slots[key] = dict(host=host['id'], rep=rep, profile=profile, build=at['runtime'], case=at['case_id'], mode=at['mode'], outcome=at['outcome'],
                    rule_id=at.get('rule_id'), capture=capnum(cap), recovery='recovery' in fname, processes=len(guids), events=len(evs), bytes=sum(idb.values()),
                    by_id={str(a): b for a, b in ids.items()}, bytes_by_id={str(a): b for a, b in idb.items()}, image_loads=sum(e['event_id'] == 7 for e in evs),
                    n_dlls=len(img), dlls=(img if at['mode'] == 'active' and rep == 1 and at['case_id'] == 'help_parent' else None), target_records=len(tgt), target_ids=dict(co.Counter(str(seen[r]['event_id']) for r in seen if str(r) in tgt)), target_bytes=sum(compact(seen[r]) for r in seen if str(r) in tgt),
                    alerts=len(rules), alert_rules=sorted({r[1] for r in rules}), alert_levels=dict(co.Counter(r[2] for r in rules)))
    return list(slots.values()), {b: dict(c) for b, c in dll.items()}

def work(job):
    osname, host = job; tmp = tempfile.mkdtemp(dir=TMP); res = {}
    try:
        for name, fn in (('p', lambda: primitives(host, osname, tmp)), ('c', lambda: linux_composites(host, tmp) if osname == 'linux' else windows_composites(host, tmp))):
            r = fn(); extra = None
            if isinstance(r, tuple): r, extra = r
            d = OUT / f'{osname[0]}{name}'; d.mkdir(parents=True, exist_ok=True)
            with open(d / f'{host["id"]}.jsonl', 'w') as f:
                for row in r: f.write(json.dumps(row, separators=(',', ':')) + '\n')
            if extra is not None: json.dump(extra, open(d / f'{host["id"]}.dll.json', 'w'))
            res[name] = len(r)
        return host['id'], res, None
    except Exception:
        return host['id'], res, traceback.format_exc()[-800:]
    finally: shutil.rmtree(tmp, ignore_errors=True)

def configure(uri, out):
    global BUCKET, PFX, OUT
    BUCKET = uri.split('/')[2]; PFX = uri.rstrip('/').split('/', 3)[3]; OUT = Path(out)

if __name__ == '__main__':
    P = sys.argv[1].rstrip('/'); FILT = sys.argv[3] if len(sys.argv) > 3 else '.'; W = int(sys.argv[4]) if len(sys.argv) > 4 else 20
    configure(P, sys.argv[2]); os.makedirs(TMP, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    for name in ('campaign.json', 'index.json'):
        fetch(f'{PFX}/{name}', str(OUT / name))
    idx = json.loads((OUT / 'index.json').read_bytes())
    if not idx['complete'] or idx['id'] != PFX.split('/')[-1]:
        raise SystemExit('Run campaign.py verify successfully before analysis')
    jobs = [(o, h) for o in ('linux', 'windows') for h in idx['hosts'][o] if re.search(FILT, h['id'])]
    with Pool(W, initializer=configure, initargs=(P, sys.argv[2])) as pool:
        for hid, res, err in pool.imap_unordered(work, jobs):
            print(hid, res, ('ERROR ' + err) if err else '', flush=True)
