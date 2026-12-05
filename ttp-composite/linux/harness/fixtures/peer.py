#!/usr/bin/env python3
"""Network peers for a case, started in a separate fixture-peer container.

The harness runs this in a container that joins the measured container's network
namespace (docker --network container:<id>). The peer's processes therefore have a
different container ID, and their own events (accepting the measured connection,
serving a session) are never attributed to the measured program. Everything here
runs before capture starts.
"""
import subprocess,sys,time
from pathlib import Path
case=sys.argv[1]
p=Path('/tmp/lab');p.mkdir(exist_ok=True)
def run(*args):return subprocess.run(args,check=True,capture_output=True,text=True).stdout
def service(args):
    with (p/'service-startup.log').open('ab') as log:
        return subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
def wait_port(port,child):
    for _ in range(100):
        if child.poll() is not None:raise RuntimeError((p/'service-startup.log').read_text())
        # Inspect listening sockets instead of consuming the fixture's first connection.
        if f':{port:04X} ' in Path('/proc/net/tcp').read_text():return
        time.sleep(.05)
    raise RuntimeError(f'Fixture port {port} never opened')

SERVICES={'proxy_environment':('http',18080),'ingress_copy':('http',18080),'web_child':('http',18080),
          'network_tool':('send',4445),'shell_network':('send',4445),'npm_network_tool':('send',4445),
          'netcat_exec':('netcat',4444),'web_reverse_shell':('shell',4446),
          'interpreter_outbound':('echo',4447),'java_class_download':('class',4448),
          'k8s_api_contact':('k8s',443),'namespace_external_connect':('send',4445)}
if case in SERVICES:
    mode,port=SERVICES[case]
    wait_port(port,service(['/usr/bin/python3','/opt/lab-fixtures/services.py',mode]))
elif case=='remote_copy':
    (p/'transfer').mkdir(exist_ok=True);(p/'transfer/payload').write_text('telemetry-lab-fixture\n')
    (p/'rsync.conf').write_text('pid file = /tmp/lab/rsync.pid\nport = 1873\nuse chroot = no\nuid = root\ngid = root\n[fixture]\npath = /tmp/lab/transfer\nread only = yes\n')
    wait_port(1873,service(['/usr/bin/rsync','--daemon','--no-detach','--config=/tmp/lab/rsync.conf']))
elif case=='ssh_nonstandard':
    # The harness copies the client key and known_hosts into the measured container.
    p.chmod(0o755)
    Path('/run/sshd').mkdir(exist_ok=True)
    run('/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',str(p/'sshkey'))
    run('/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',str(p/'hostkey'))
    (p/'authorized_keys').write_text((p/'sshkey.pub').read_text())
    (p/'known_hosts').write_text('[198.18.0.1]:4444 '+(p/'hostkey.pub').read_text())
    # An unusable password entry for the key-only test account; password auth stays disabled.
    Path('/etc/shadow').write_text('labfixture:x:20000:0:99999:7:::\n')
    (p/'sshd.conf').write_text('Port 4444\nListenAddress 198.18.0.1\nHostKey /tmp/lab/hostkey\nPidFile /tmp/lab/sshd.pid\nAuthorizedKeysFile /tmp/lab/authorized_keys\nStrictModes no\nUsePAM no\nPasswordAuthentication no\nKbdInteractiveAuthentication no\nPubkeyAuthentication yes\nAllowUsers labfixture\n')
    wait_port(4444,service(['/usr/sbin/sshd','-D','-e','-f',str(p/'sshd.conf')]))
else:
    raise SystemExit(f'No network peer for {case}')
print('PEER_READY')
