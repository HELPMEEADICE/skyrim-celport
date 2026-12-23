from pathlib import Path
import hashlib,json,zipfile,collections,sys,subprocess
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=Path('Gakumas_Mod');h=d/'src/Actor'
a=(d/'actor.txt').read_text().strip()
frozen=json.loads(Path('freeze.json').read_text())
assert all(sha(Path(k))==v for k,v in frozen.items())
events=[json.loads(s) for s in Path('events.jsonl').read_text('utf8').splitlines()]
subprocess.run([sys.executable,'-B','cost.py'],check=True)
report=dict(actor=a,source=sha(d/'source.vrm'),freeze_valid=True,changes=[f.name for f in h.glob('*.py') if frozen.get(str(Path('template')/f.name))!=sha(f)],tools=collections.Counter(x[0] for x in events if len(x)==1 or isinstance(x[1],str)),failures=[x[0] for x in events if len(x)>1 and x[0]!='diagnosis' and x[0]!='diagnosis' and type(x[1])==int and x[1]],cost=json.loads(Path('cost.json').read_text())['totals'])
if (h/'mapping.json').exists():
 m=json.loads((h/'mapping.json').read_text())
 report['map']=dict(humanoid=len(m['human']),mapped=sum(bool(b) for b in m['human'].values()),scale=m['scale'],meshes=len(m['meshes']),vertices=sum(x['count'] for x in m['meshes'].values()),max_error=max(x['error'] for x in m['meshes'].values()),body=collections.Counter(x[2] for x in m['meshes']['Geo_Body_0']['bones'].values()))
for name in ['motion','metrics']:
 if (h/(name+'.json')).exists():
  v=json.loads((h/(name+'.json')).read_text())
  if name=='motion':
   r=[row for g in v.values() for row in g.values() if type(row)==list]
   v=dict(min_p01=min(x[0] for x in r),max_p99=max(x[1] for x in r),peak=max(x[2] for x in r))
  report[name]=v
if Path('verdict.json').exists():
 report['verdict']=json.loads(Path('verdict.json').read_text('utf8'))
 if report['verdict']['status']=='finish':
  z=Path(a+'_v14.zip')
  with zipfile.ZipFile(z) as zipf:
   assert not zipf.testzip()
   files=[x for x in zipf.namelist() if not x.endswith('/')]
   assert a+'.esp' in files
   assert all('hanamiume' not in x.lower() and '..' not in x and not x.startswith('/') for x in files)
   for p in (d/'build'/a).rglob('*'):
    if p.suffix.lower() in ['.dds','.tri','.nif']:assert zipf.read(p.relative_to(d/'build'/a).as_posix())==p.read_bytes()
   report['zip']=dict(files=len(files),sha256=sha(z),types=collections.Counter(Path(x).suffix for x in files))
  for n in ['angles','motion','check','audit','close','detail','boots','shoulders','wide']:
   assert sha(h/(n+'.png'))==[x[2] for x in events if x[:2]==['view',n+'.png']][-1]
  report['views_current']=True
Path('summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(str(report)[:900])
