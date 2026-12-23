from pathlib import Path
from recovery import Recovery,classify
import json,shutil,tempfile
import os
root=Path(__file__).resolve().parent
os.chdir(root)
with tempfile.TemporaryDirectory(dir=root) as t:
 r=Path(t);shutil.copy('lessons.json',r)
 paths=[r/'Gakumas_Mod'/k for k in ['src/Actor/outfit.py','src/Actor/wide.png','build/X/foo.nif']]
 for p in paths:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'good')
 events=[];m=Recovery(r,'X',events.append)
 m.assess('validation','PASS []',True)
 for p in paths:p.write_bytes(b'bad')
 assert '回滚' in m.assess('validation','neckline mismatch',False)
 assert all(p.read_bytes()==b'good' for p in paths)
 paths[0].write_bytes(b'other');m.assess('outfit','ValueError',False)
 assert paths[0].read_bytes()==b'good'
 print(events)
from supervisor import Supervisor
import re
agent=Path('agent.py').read_text('utf8')
event=lambda x:None
exec(agent[agent.index('def parse(s):'):agent.index('import recovery as recovery_module')])
assert parse('["build"]')['actions']==[['build']]
assert parse('{"actions":[["read","outfit.py"],["build"]]}')['actions'][1]==['build']
exec(agent[agent.index('def feedback('):agent.index('first=True')])
assert 'FAIL' in feedback(1,dict(shoulder=1,mesh=0),'static failure')
for key in ('parse','package'):
 controller=Supervisor()
 for i in range(2):controller.note(key,'failed')
 assert controller.restart()==key
controller=Supervisor()
for i in range(3):controller.result(True,(1,1,40))
assert controller.restart()=='unchanged'
print('V13 incident replay passed')
