from pathlib import Path
import shutil,sys,win32security as w
import hashlib,json,os
os.chdir(Path(__file__).resolve().parent)
actor,source=sys.argv[1:]
assert actor.isascii() and actor.isalpha() and Path(source).suffix.lower()=='.vrm' and Path(source).is_file()
assert not Path('usage.jsonl').exists() and not Path('Gakumas_Mod').exists(),'Use a fresh run directory'
Path('freeze.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path('lessons.json'),Path('evidence.json'),*Path('template').glob('*'),*Path('.').glob('*.py')]},indent=2))
d=Path('Gakumas_Mod');h=d/'src/Actor'
d.mkdir()
s=w.GetFileSecurity(str(d),4);acl=s.GetSecurityDescriptorDacl();acl.AddAccessAllowedAceEx(2,3,0x1301bf,w.ConvertStringSidToSid(os.environ['CELPORT_WORKER_SID']));w.SetNamedSecurityInfo(str(d),1,4,None,None,acl,None)
h.mkdir(parents=True)
(d/'actor.txt').write_text(actor)
shutil.copyfile(source,d/'source.vrm')
for f in Path('template').glob('*'):
 if f.is_file():shutil.copyfile(f,h/f.name)
