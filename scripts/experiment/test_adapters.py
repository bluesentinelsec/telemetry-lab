import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from composites import LinuxComposites
from engine import campaign
from primitives import Primitives


class PrimitiveBoundaryTests(unittest.TestCase):
    def test_actual_subprocess_corruption_is_replaced(self):
        import os,sys
        if os.name=='nt':self.skipTest('Executable script fixture uses POSIX shebang')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'tmon').mkdir();(root/'ttp-primitives/linux-c-glibc').mkdir(parents=True)
            exe=root/'ttp-primitives/linux-c-glibc/empty';exe.write_text('test fixture')
            tmon=root/'tmon/tmon';tmon.write_text('#!'+sys.executable+'\n'+'''import json,sys
from pathlib import Path
raw=Path(sys.argv[sys.argv.index('-o')+1]); state=Path(__file__).with_name('state')
n=int(state.read_text())+1 if state.exists() else 1;state.write_text(str(n))
raw.write_text('{broken' if n==1 else json.dumps({'record':'event'})+'\\n'+json.dumps({'record':'summary','target_exit_code':0,'dropped':0,'total_events':1})+'\\n')
''');tmon.chmod(0o755)
            adapter=Primitives(root,'linux','test',lambda slot:None)
            summary=campaign(root/'out',[dict(config='linux-c-glibc',case='empty',repetition=1)],adapter,retry_delay=0)
            self.assertTrue(summary['complete']);self.assertEqual(summary['retries'],1)

    def test_windows_warm_up_loads_every_planned_executable_once_and_linux_does_nothing(self):
        plan=[dict(config=c,case=k,repetition=r) for r in (1,2) for c in ('windows-c-ucrt','windows-go-static') for k in ('empty','file_io')]
        loaded=[]
        warmed=Primitives(Path('bundle'),'windows','test',lambda slot:None).warm_up(plan,load=loaded.append)
        self.assertEqual(warmed,['windows-c-ucrt/empty.exe','windows-c-ucrt/file_io.exe','windows-go-static/empty.exe','windows-go-static/file_io.exe'])
        self.assertEqual(loaded,[Path('bundle')/'ttp-primitives'/Path(name) for name in warmed])
        def refuse(path):raise AssertionError('Linux has no warm-up')
        self.assertEqual(Primitives(Path('bundle'),'linux','test',lambda slot:None).warm_up(plan,load=refuse),[])

    def test_a_program_loaded_for_warm_up_never_runs(self):
        import os,sys
        if os.name!='nt':self.skipTest('Creates a suspended Windows process')
        from primitives import load_without_running
        with tempfile.TemporaryDirectory() as temp:
            marker=Path(temp)/'ran.txt'
            # The interpreter would write the marker as soon as it ran; started suspended and terminated, it cannot.
            script=Path(temp)/'sitecustomize.py';script.write_text(f'open({str(marker)!r},"w").close()\n')
            with patch.dict(os.environ,{'PYTHONPATH':temp}):
                load_without_running(sys.executable)
            self.assertFalse(marker.exists())
            with self.assertRaises(OSError):load_without_running(Path(temp)/'missing.exe')

    def test_behavior_failure_survives_simultaneous_falco_error(self):
        class Fake:
            def execute(self,case,config,dest,image):
                dest.mkdir();(dest/'execution.json').write_text(json.dumps(dict(returncode=1,stdout='',stderr='bad')))
                raise OSError('collector crashed')
            def score(self,*args):return dict(behavior_ok=False)
        with tempfile.TemporaryDirectory() as temp:
            adapter=object.__new__(LinuxComposites);adapter.cov=Fake();adapter.image='frozen';adapter.cases={'test':{'id':'test'}}
            result=adapter.execute(dict(case='test',config='cfg',mode='active'),Path(temp))
            self.assertEqual(result['status'],'behavior-failure')

if __name__=='__main__':unittest.main()
