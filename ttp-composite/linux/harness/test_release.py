"""Ensure the C, C++, Go, and Rust suites survive release assembly without inventing ports."""
import json
import hashlib
import subprocess
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path


class ReleaseTests(unittest.TestCase):
    def test_implemented_coverage_is_packaged_with_its_pinned_mapping(self):
        repo=Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);components=root/'components';output=root/'out'
            def fixture(name):
                p=components/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
            for name in ('tmon-linux/tmon','tmon-windows/tmon.exe','tap/linux/tap','tap/windows/tap.exe'):
                fixture(name)
            fixture('tmon-windows/__pycache__/cached.pyc')
            linux=['linux-c-glibc','linux-c-musl','linux-cpp-libstdcxx','linux-cpp-libcxx',
                   'linux-go-cgo','linux-go-static','linux-rust-gnu','linux-rust-musl']
            windows=['windows-c-ucrt','windows-c-msvcrt','windows-cpp-libstdcxx',
                     'windows-cpp-libcxx','windows-go-cgo','windows-go-static',
                     'windows-rust-msvc-dynamic','windows-rust-gnu']
            for config in linux+windows:
                win=config.startswith('windows');suffix='.exe' if win else ''
                primitives=['empty','file_io','spawn','process_enumeration','thread_create',
                            'directory_enumeration','memory_allocate','pipe_ipc','tcp_client',
                            'tcp_server','dns_lookup','http_client']
                if not win:
                    primitives+=['process_exec']
                for name in primitives:fixture(config+'/'+name+suffix)
            fixture('windows-rust-msvc-dynamic/VCRUNTIME140.dll')
            for config in linux:
                fixture('composite-'+config+'/falco_helper')
                ids=[c['id'] for c in json.loads((repo/'ttp-composite/linux/harness/manifest.json').read_text())['cases']]
                for name in ids+['negative','fixture_prepare']:
                    fixture('composite-'+config+'/coverage/'+name)
                    (components/('composite-'+config+'/coverage/'+name)).write_text('standalone '+name)
            windows_composites=windows
            selected=json.loads((repo/'ttp-composite/windows/harness/selection.json').read_text())['candidates']
            windows_composites=[c for c in windows_composites if (repo/'ttp-composite/windows'/c.split('-')[1]).is_dir()]
            for config in windows_composites:
                programs=[]
                for case in selected:
                    fixture('composite-'+config+'/coverage/'+case['case_id']+'.exe')
                    programs.append(dict(case_id=case['case_id'],sha256=hashlib.sha256(b'fixture').hexdigest()))
                (components/('composite-'+config+'/coverage/build-manifest.json')).write_text(json.dumps(dict(programs=programs,dependent_dlls=[])))
            for config in set(windows[2:4]) & set(windows_composites):
                fixture('composite-'+config+'/coverage/libfixture.dll')
            subprocess.run(['bash','scripts/assemble-release.sh','test',str(components),str(output)],
                           cwd=repo,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            with tarfile.open(output/'telemetry-lab-test-linux.tar.gz') as archive:
                names=set(archive.getnames());prefix='telemetry-lab-test-linux/ttp-composite/'
                self.assertFalse(any('__pycache__' in name for name in names))
                for config in linux:
                    for name in ids+['negative','fixture_prepare']:
                        self.assertIn(prefix+config+'/coverage/'+name,names)
                    self.assertNotIn(prefix+config+'/falco_cases',names)
                    self.assertIn(prefix+config+'/falco_helper',names)
                self.assertNotIn(prefix+'linux-c-glibc/reverse_shell',names)
                self.assertNotIn(prefix+'linux-c-glibc/imds',names)
                self.assertIn(prefix+'coverage/manifest.json',names)
                self.assertIn(prefix+'coverage/rules/falco_rules.yaml',names)
            with zipfile.ZipFile(output/'telemetry-lab-test-windows.zip') as archive:
                names=set(archive.namelist());prefix='telemetry-lab-test-windows/ttp-composite/'
                self.assertFalse(any('__pycache__' in name for name in names))
                for config in windows_composites:
                    for case in selected:
                        self.assertIn(prefix+config+'/coverage/'+case['case_id']+'.exe',names)
                    self.assertIn(prefix+config+'/coverage/build-manifest.json',names)
                for config in set(windows[2:4]) & set(windows_composites):
                    self.assertIn(prefix+config+'/coverage/libfixture.dll',names)
                manifest=json.loads(archive.read('telemetry-lab-test-windows/manifest.json'))
                self.assertEqual(manifest['configs'],windows)
                self.assertCountEqual(manifest['composite_configs'],windows_composites)
                self.assertEqual(len(manifest['primitives']),12)
                self.assertCountEqual(manifest['composites'], [r['case_id'] for r in selected])
                self.assertNotIn(prefix+'windows-c-ucrt/reverse_shell.exe',names)
                self.assertNotIn('process_exec',manifest['primitives'])
                for config in windows:
                    for primitive in manifest['primitives']:
                        self.assertIn('telemetry-lab-test-windows/ttp-primitives/'+config+'/'+primitive+'.exe',names)
                # Dynamically linked runtimes ship beside the primitives.
                self.assertIn('telemetry-lab-test-windows/ttp-primitives/windows-rust-msvc-dynamic/VCRUNTIME140.dll',names)
                for support in ['selection.json','rule-inventory.csv','analyze.py'] + (['run.ps1','run-batch.ps1','run_native.py'] if selected else []):
                    self.assertIn(prefix+'coverage/'+support,names)


if __name__=='__main__': unittest.main()
