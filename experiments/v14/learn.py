"""Index proven failure-to-release transitions. Store evidence only, never import old model code."""
from pathlib import Path
import json,hashlib,zipfile,re
from recovery import classify
def update(base):
 lessons=json.loads((base/'lessons.json').read_text('utf8'))
 refs={}
 for run in sorted(base.parent.glob('v*_*/summary.json')):
  if run.is_symlink():continue
  d=run.parent
  if d.resolve()!=d:continue
  x=json.loads(run.read_text('utf8'))
  if not isinstance(x,dict) or not (x.get('freeze_valid') and x.get('views_current') and x.get('zip')):continue
  if x.get('verdict',{}).get('status')!='finish':continue
  actor=x['actor']
  if not re.fullmatch('[A-Za-z]+',actor):continue
  z=next(d.glob(actor+'_v*.zip'),None)
  if not z or hashlib.sha256(z.read_bytes()).hexdigest()!=x['zip']['sha256']:continue
  if 'PASS []' not in (d/'qa'/(actor+'.geometry.log')).read_text('utf8'):continue
  events=[json.loads(s) for s in (d/'events.jsonl').read_text('utf8').splitlines()]
  errors=set()
  for e in events:
   if e[0]=='validation' and e[1]:errors.update(classify('validation',e[2]))
   if e[0]=='gates' and e[1].get('shoulder'):errors.add('shoulder')
  # A reverted regression is a negative example, not evidence for a repair.
  if any(e[0]=='rollback' for e in events):
   first=next((e for e in events if e[0]=='validation'),None)
   original=set(classify('validation',first[2])) if first and first[1] else set()
   if 'motion' not in original:errors.discard('motion')
  # An improvement is evidence only if measured before a confirmed passing release.
  changed=[k for k in x['changes'] if re.fullmatch('[A-Za-z_]+.py',k) and (d/'template'/k).is_file()]
  if not changed:continue
  for k in errors-{'other'}:
   if k in lessons:refs.setdefault(k,[]).append(dict(run=d.name,files=changed,sha256=x['zip']['sha256']))
 for k,entries in refs.items():
  files=sorted(set(f for e in entries for f in e['files']))
  lessons[k]+=' 历史通过案例共同改动候选模块（相关性，未证明因果，勿照搬数值）：'+', '.join(files)
 return lessons,refs
if __name__=='__main__':
 root=Path(__file__).resolve().parent
 lessons,refs=update(root)
 (root/'evidence.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),'utf8')
 print({k:len(v) for k,v in refs.items()})
