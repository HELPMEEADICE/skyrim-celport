"""Host-side diagnostics and transaction history. No execution of model code."""
import json,re,hashlib,math,os
from pathlib import Path
def classify(stage,text):
 if stage!='validation':return ['build:'+stage]
 text='\n'.join(line for line in text.splitlines() if line.startswith(('FAIL ','shoulder test ','Traceback ','AssertionError','ValueError','TypeError','  File ','    assert ')) or 'skin reappears at' in line)
 rules={'motion':r'\bratios\b|motion\.json' ,'neck':r'neck accessory|collar skin|neckline mismatch|open neckline|neck bridge','shoulder':r'shoulder target|local distortion|lower sleeve|baseline changed|shoulder_check\.py','material':r'texture mismatch|invalid DDS|diffuse should|material or mesh','foot':r'footwear mismatch|shoe or stocking|leg color|visible hem|component .*? lost [0-9]','wrist':r'wrist seam|palm remains|cuff geometry|finger geometry','mesh':r'collapsed triangles|invalid|topology|bone mapping|silhouette'}
 return [k for k,v in rules.items() if re.search(v,text,re.I)] or ['other']
def score(stage,text,ok):
 if ok:return [0,0,0],[]
 keys=classify(stage,text)
 rays=[int(x) for x in re.findall(r'collar skin reappears at (\d+)',text)]
 bad=len(re.findall(r'neckline mismatch|skin reappears|shoulder target missed|component .*? lost',text))
 return [1 if stage=='validation' else 2,len(keys),sum(rays)+bad*10],keys
class Recovery:
 def __init__(self,root,actor,event):
  self.root=Path(root)
  self.home=self.root/'Gakumas_Mod'
  self.h=self.home/'src/Actor'
  self.dest=self.home/'build'/actor
  self.event=event
  self.history=self.root/'history'
  self.history.mkdir(exist_ok=True)
  self.lessons=json.loads((self.root/'lessons.json').read_text('utf8'))
  self.best=None;self.rank=[3,0,0];self.attempt=0;self.rejected=set()
  self.start=self.history/'original'
  if not self.start.exists():self.start=self.snapshot('original',False)
  else:
   self.attempt=max([int(d.name[3:]) for d in self.history.glob('run*') if d.name[3:].isdigit()]+[0])
   log=self.root/'events.jsonl'
   if log.is_file():
    entries=[json.loads(line) for line in log.read_text('utf8').splitlines()]
    points=[e for e in entries if e[0]=='checkpoint' and re.fullmatch(r'run[0-9]+',e[1]) and (self.history/e[1]/'manifest.json').is_file()]
    scores=[e[3] for e in entries if e[0]=='diagnosis']
    if points and len(scores)>=3 and scores[-1]==scores[-2]==scores[-3] and scores[-1][0]!=0:
     self.best=self.history/points[-1][1]
     self.rollback('restart after unchanged scores')
     self.best=None
 def safe(self,f):
  if not f.is_relative_to(self.home) or f.resolve()!=f or (f.exists() and (f.stat().st_nlink!=1 or f.is_symlink())):raise ValueError('unsafe workspace entry')
  return f
 def files(self,full):
  yield from self.h.glob('*.py')
  if full:
   for ext in ['*.png','*.json']:yield from self.h.glob(ext)
   for f in self.dest.rglob('*'):
    if f.is_file():yield f
 def snapshot(self,label,full=True):
  path=self.history/label;path.mkdir()
  sums={}
  for f in self.files(full):
   name=f.relative_to(self.home)
   content=self.safe(f).read_bytes()
   h=hashlib.sha256(content).hexdigest()
   obj=self.history/h
   if not obj.exists():obj.write_bytes(content)
   sums[name.as_posix()]=h
  (path/'manifest.json').write_text(json.dumps(sums))
  for f in self.root.glob('before_*.nif') if full else []:(path/f.name).write_bytes(f.read_bytes())
  return path
 def rollback(self,reason):
  path=self.best or self.start
  sums=json.loads((path/'manifest.json').read_text())
  for f in list(self.files(bool(self.best))):
   if f.relative_to(self.home).as_posix() not in sums:self.safe(f).unlink()
  for k,h in sums.items():
   f=self.safe(self.home/k);f.parent.mkdir(exist_ok=True,parents=True)
   b=(self.history/h).read_bytes();assert hashlib.sha256(b).hexdigest()==h
   f.write_bytes(b)
  for f in path.glob('before_*.nif'):(self.root/f.name).write_bytes(f.read_bytes())
  self.event(['rollback',path.name,reason])
  return '已回滚至 '+path.name+'，刚才收到的是失败版数据。必须重新build看图，不能直接打包。'
 def assess(self,stage,text,ok):
  self.attempt+=1
  rank,keys=score(stage,text,ok)
  notes=[]
  if not ok and stage=='validation' and (self.h/'motion.json').exists():
   motion=json.loads((self.h/'motion.json').read_text())
   vals=[(x[2],x[0],wt,pose) for wt,tests in motion.items() for pose,x in tests.items() if isinstance(x,list)]
   if vals and (max(vals)[0]>=2.5 or min(x[1] for x in vals)<=.5):
    rank[2]+=int(1000*max(vals)[0])
    notes.append('峰值、低分位、体重、姿势 '+str(max(vals)))
  if 'shoulder' in keys and (self.root/'shoulders.json').exists():
   for row in json.loads((self.root/'shoulders.json').read_text()):
    lo,hi=row['stretch']
    rank[2]+=round(1000*(max(0,.64-lo)+max(0,hi-1.32)))
    notes.append('静态肩部（对应 shoulder_check.py，以同姿势开启/关闭形变后比较，与动作权重无关）体重 %s 局部伸缩 %.5f..%.5f，范围应为0.64至1.32，宽度误差 %.4f；宽度已合格时优先平滑过渡。'%(row['weight'],lo,hi,row['after']-row['target']))
  if 'neck' in keys:
   leaks=re.findall(r'collar skin reappears at (\d+) samples weight=(\d+) side=(-?\d+) yaw=(-?\d+) pitch=(-?\d+)',text)
   if leaks:notes.append('最严重穿插 (点数,体重,前1后-1,转头,俯仰) '+str(max(leaks,key=lambda x:int(x[0]))))
  for k in keys:notes.append(k+' '+self.lessons.get(k,self.lessons['other']))
  self.latest=rank
  self.event(['diagnosis',self.attempt,stage,rank,keys,notes])
  if rank<self.rank and rank[0]<2:
   self.best=self.snapshot('run%03d'%self.attempt);self.rank=rank
   self.event(['checkpoint',self.best.name,rank])
  elif rank==self.rank and rank[0]==1:
   now={p.relative_to(self.home).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in self.h.glob('*.py') if (self.root/'template'/p.name).is_file()}
   old=json.loads((self.best/'manifest.json').read_text())
   if any(old.get(k)!=v for k,v in now.items()):
    notes.append(self.rollback('unchanged failure score'))
  elif rank>self.rank or rank[0]==2:
   notes.append(self.rollback(stage))
  return '\n'.join(notes) or '全部数值验收通过。请核对最新图片，有实质问题才修改。'
