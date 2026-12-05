#!/usr/bin/env python3
"""Resolve the stock miner-domain lists only to an isolated lab address.

Run on the disposable detector host before Falco starts. No public miner DNS
or network access is required. Original rule predicates remain unchanged.
"""
import hashlib,json
from pathlib import Path
import yaml
here=Path(__file__).resolve().parent.parent
entries=yaml.safe_load((here/'rules/falco-sandbox_rules.yaml').read_text())
names=sorted({name for x in entries if x.get('list') in {'miner_domains','http_miner_domains','https_miner_domains'} for name in x['items']})
assert names and all(all(c.isalnum() or c in '.-' for c in name) for name in names)
begin='# BEGIN TELEMETRY LAB MINER FIXTURES\n';end='# END TELEMETRY LAB MINER FIXTURES\n'
p=Path('/etc/hosts');text=p.read_text()
if begin in text:
    head,tail=text.split(begin,1);_,tail=tail.split(end,1);text=head+tail
# The Kubernetes API server's cluster name, for 'Contact K8S API Server From Container'.
# A dedicated address keeps every other fixture connection from matching that name.
K8S_API=('198.18.0.6','kubernetes.default.svc.cluster.local')
block=begin+''.join('198.18.0.1 '+name+'\n' for name in names)+K8S_API[0]+' '+K8S_API[1]+'\n'+end
p.write_text(text.rstrip()+'\n'+block)
receipt=Path('/var/lib/telemetry-lab');receipt.mkdir(parents=True,exist_ok=True)
(receipt/'miner-dns-fixture.json').write_text(json.dumps({'address':'198.18.0.1','names':names,'kubernetes_api':dict(zip(('address','name'),K8S_API)),'block_sha256':hashlib.sha256(block.encode()).hexdigest()},indent=2)+'\n')
