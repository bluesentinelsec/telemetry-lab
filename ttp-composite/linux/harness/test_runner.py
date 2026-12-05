import json
import subprocess
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import run as collector
from run import attributed_alerts, health_ok, score, suite_ok
from validate_manifest import validate


class EvidenceTests(unittest.TestCase):
    def test_only_matching_container_alerts_are_scored(self):
        def event(cid, rule):
            return json.dumps({'rule':rule,'output_fields':{'container.id':cid}})
        log='\n'.join(['not json', event('abc','short'), event('b'*12,'unrelated'),
                       event('a'*12,'target'), json.dumps({'rule':'missing container'})])
        self.assertEqual([a['rule'] for a in attributed_alerts(log,'a'*64)], ['target'])

    def test_wrong_rule_does_not_satisfy_target(self):
        run=subprocess.CompletedProcess([],0,'CASE_OK example\n','')
        result=score({'id':'example','rule':'target'},run,[{'rule':'other'}],True,{'target'})
        self.assertTrue(result['valid'])
        self.assertFalse(result['target_fired'])

    def test_failed_behavior_is_invalid_even_if_target_alerts(self):
        run=subprocess.CompletedProcess([],1,'','failure')
        result=score({'id':'example','rule':'target'},run,[{'rule':'target'}],True,{'target'})
        self.assertFalse(result['valid'])

    def test_marker_and_collection_health_are_required(self):
        for text,healthy in [('',True),('CASE_OK wrong\n',True),('CASE_OK example\n',False)]:
            run=subprocess.CompletedProcess([],0,text,'')
            self.assertFalse(score({'id':'example','rule':'target'},run,[],healthy,{'target'})['valid'])

    def test_drops_and_detector_restart_invalidate_collection(self):
        before={'service':'pid=10','counters':{'n_drops':0,'n_evts':10}}
        self.assertTrue(health_ok(before,{'service':'pid=10','counters':{'n_drops':0,'n_evts':20}}))
        self.assertFalse(health_ok(before,{'service':'pid=10','counters':{'n_drops':1,'n_evts':20}}))
        self.assertFalse(health_ok(before,{'service':'pid=11','counters':{'n_drops':0,'n_evts':20}}))
        self.assertFalse(health_ok(before,{'service':'pid=10','counters':{'n_drops':0,'n_evts':5}}))

    def test_negative_control_detects_selected_rule_contamination(self):
        run=subprocess.CompletedProcess([],0,'CASE_OK negative\n','')
        result=score({'id':'negative'},run,[{'rule':'target'}],True,{'target'})
        self.assertFalse(result['negative_control_ok'])

    def test_same_binary_control_requires_control_marker_and_no_selected_alerts(self):
        case={'id':'example','rule':'target','control':True}
        run=subprocess.CompletedProcess([],0,'CONTROL_OK example\n','')
        result=score(case,run,[],True,{'target'})
        self.assertTrue(result['valid'])
        self.assertTrue(result['negative_control_ok'])
        self.assertIsNone(result['target_fired'])
        contaminated=score(case,run,[{'rule':'target'}],True,{'target'})
        self.assertFalse(contaminated['negative_control_ok'])
        wrong=subprocess.CompletedProcess([],0,'CASE_OK example\n','')
        self.assertFalse(score(case,wrong,[],True,{'target'})['valid'])

    def test_valid_runtime_miss_is_retained_without_disqualifying_demonstrated_rule(self):
        hit={'case':'example','config':'glibc','valid':True,'target_rule':'target','target_fired':True}
        miss={**hit,'config':'musl','target_fired':False}
        control={'case':'example','valid':True,'control':True,'negative_control_ok':True}
        records=[hit,miss,control.copy(),control.copy()]
        self.assertTrue(suite_ok(records,{'target'}))
        self.assertFalse(suite_ok([miss,control],{'target'}))
        records[-1]={**control,'negative_control_ok':False}
        self.assertFalse(suite_ok(records,{'target'}))
        self.assertFalse(suite_ok([hit,{**miss,'valid':False},control],{'target'}))

    def test_timeout_preserves_partial_output_before_cleanup(self):
        def command(args,**kwargs):
            return '-- cursor: test' if args[0]=='journalctl' else 'a'*64
        def process(args,**kwargs):
            if args[:2]==['docker','exec']:
                raise subprocess.TimeoutExpired(args,20,output=b'partial output',stderr=b'partial error')
            return subprocess.CompletedProcess(args,0,b'',b'')
        with tempfile.TemporaryDirectory() as tmp, patch.object(collector,'command',side_effect=command), patch.object(collector,'detector_state',return_value={}), patch.object(collector.time,'sleep'), patch.object(collector.subprocess,'run',side_effect=process):
            dest=Path(tmp)/'attempt'
            with self.assertRaises(subprocess.TimeoutExpired):collector.execute({'id':'probe'},'cfg',dest,'image')
            self.assertEqual((dest/'stdout.txt').read_text(),'partial output')
            self.assertTrue(json.loads((dest/'execution.json').read_text())['timed_out'])

    def test_fixture_peer_alerts_are_kept_apart_and_peer_is_removed(self):
        measured,peer='a'*64,'b'*64
        target=next(c['rule'] for c in validate()['cases'] if c['id']=='netcat_exec')
        log=json.dumps({'rule':target,'output_fields':{'container.id':peer[:12]}})
        removed=[]
        def command(args,**kwargs):
            if args[0]=='journalctl':return log if '--after-cursor' in args else '-- cursor: test'
            return {'create':measured,'run':peer}.get(args[1],'')
        def process(args,**kwargs):
            if args[:2]==['docker','rm']:removed.extend(args[3:])
            return subprocess.CompletedProcess(args,0,'CASE_OK netcat_exec\n','')
        with tempfile.TemporaryDirectory() as tmp, patch.object(collector,'command',side_effect=command), patch.object(collector,'detector_state',return_value={}), patch.object(collector.time,'sleep'), patch.object(collector.subprocess,'run',side_effect=process):
            dest=Path(tmp)/'attempt'
            record=collector.execute({'id':'netcat_exec','rule':target},'cfg',dest,'image')
            self.assertFalse(record['target_fired'])
            self.assertEqual(record['peer_container_id'],peer)
            self.assertEqual([a['rule'] for a in json.loads((dest/'peer-alerts.json').read_text())],[target])
            self.assertEqual(sorted(removed),[measured,peer])

    def test_peer_witness_file_is_shared_with_both_containers(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            measured=collector.container_options({'id':'netcat_exec'},out)
            self.assertIn(f'type=bind,src={out.resolve()/"peer-received"},dst=/tmp/lab/received',measured)
            self.assertEqual(collector.peer_witness({'id':'network_tool'},out),[])
            self.assertLessEqual(collector.PEER_WITNESS_CASES,collector.PEER_CASES)

    def test_deployed_child_alerts_are_attributed_and_child_removed(self):
        measured,child='a'*64,'c'*64
        target=next(c['rule'] for c in validate()['cases'] if c['id']=='root_container_launch')
        log=json.dumps({'rule':target,'output_fields':{'container.id':child[:12]}})
        removed=[]
        def command(args,**kwargs):
            if args[0]=='journalctl':return log if '--after-cursor' in args else '-- cursor: test'
            if args[1]=='events':return measured+'\n'+child
            return {'create':measured,'image':'sha256:base'}.get(args[1],'')
        def process(args,**kwargs):
            if args[:2]==['docker','rm']:removed.extend(args[3:])
            if args[:3]==['docker','image','inspect']:return subprocess.CompletedProcess(args,0,'sha256:base','')
            return subprocess.CompletedProcess(args,0,'CASE_OK root_container_launch\n','')
        with tempfile.TemporaryDirectory() as tmp, patch.object(collector,'command',side_effect=command), patch.object(collector,'detector_state',return_value={}), patch.object(collector.time,'sleep'), patch.object(collector.subprocess,'run',side_effect=process):
            record=collector.execute({'id':'root_container_launch','rule':target},'cfg',Path(tmp)/'attempt','image')
        self.assertTrue(record['target_fired'])
        self.assertEqual(record['child_container_ids'],[child])
        self.assertIn(child,removed)

    def test_every_peer_case_has_a_network_peer(self):
        import ast
        tree=ast.parse((Path(__file__).parent/'fixtures/peer.py').read_text())
        services=next(n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='SERVICES')
        peers={k.value for k in services.keys}|{n.comparators[0].value for n in ast.walk(tree)
               if isinstance(n,ast.Compare) and getattr(n.left,'id','')=='case' and isinstance(n.comparators[0],ast.Constant)}
        self.assertEqual(peers,collector.PEER_CASES)
        self.assertLessEqual(peers,{c['id'] for c in validate()['cases']})

    def test_snapshot_and_mapping_integrity(self):
        self.assertEqual(len(validate()['cases']),89)


if __name__=='__main__':
    unittest.main()
