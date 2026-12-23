from pathlib import Path
from learn import update
import json,shutil,sys,subprocess,os,re
base=Path(__file__).resolve().parent
actor,cn,vrm=sys.argv[1:]
assert re.fullmatch('[A-Za-z]+',actor) and Path(vrm).is_file()
if not __debug__ or sys.platform!='win32':raise RuntimeError('Windows with assertions enabled required')
for option in ['CELPORT_API_BASE','CELPORT_MODEL','CELPORT_WORKER_SID']:
 if not os.environ.get(option):raise RuntimeError('Missing '+option)
for dep in ['blind','neck_agent/qa/package.py','neck_agent/qa/keep.json','Polish_n.dds']:
 if not (base.parent/dep).exists():raise FileNotFoundError('Missing local adapter or asset: '+dep)
dest=base.parent/('v14_'+actor);dest.mkdir()
for f in base.glob('*.py'):
 if f.stem in 'agent recovery supervisor jewelry_check paired_edges box collar cost crops guard inspect_nif prep regression release summarize visual worker accessories footwear_review static shoulder_check'.split():shutil.copyfile(f,dest/f.name)
lessons,refs=update(base)
(dest/'lessons.json').write_text(json.dumps(lessons,ensure_ascii=False,indent=2),'utf8')
(dest/'evidence.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),'utf8')
shutil.copytree(base/'template',dest/'template',ignore=shutil.ignore_patterns('__pycache__'))
shutil.copyfile(base.parent/'Polish_n.dds',dest/'template/Polish_n.dds')
shutil.copytree(base.parent/'neck_agent/qa',dest/'qa',ignore=shutil.ignore_patterns('Gakumas_Mod','AppData','*.log'))
env=dict(os.environ,TEMP=str(dest),TMP=str(dest),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
def call(*args):subprocess.run([sys.executable,'-B',*args],cwd=dest,env=env,check=True)
call('prep.py',actor,str(Path(vrm).resolve()))
module=dest/'Gakumas_Mod/src/Actor/shoulder_fit.py'
try:
 module.write_text('def fit(v,*args):return v\n')
 call('regression.py','vrm','fixed','automap','head','outfit','apply_skin')
 for wt in (0,1):shutil.copyfile(dest/'Gakumas_Mod/build'/actor/'Meshes'/actor/'clothes'/f'RevueOutfit_{wt}.nif',dest/f'initial_{wt}.nif')
except subprocess.CalledProcessError as e:
 (dest/'bootstrap_error.txt').write_text(str(e),'utf8')
finally:shutil.copyfile(dest/'template/shoulder_fit.py',module)
try:call('agent.py',cn)
finally:
 if (dest/'usage.jsonl').exists():call('summarize.py')
