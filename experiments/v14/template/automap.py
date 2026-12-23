from probe import *
from scipy.spatial.transform import Rotation
j=json.loads((D/'source.json').read_text('utf8'))
nodes=j['nodes']
parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
def world(i):
 n=nodes[i];a=np.eye(4);a[:3,3]=n.get('translation',[0]*3);a[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1]*3))
 if 'matrix' in n:a=np.array(n['matrix']).reshape(4,4).T
 return world(parents[i])@a if i in parents else a
human={b['node']:k for k,b in j['extensions']['VRMC_vrm']['humanoid']['humanBones'].items()}
xyz={k:world(i)[[0,2,1],3]*[-1,1,1] for i,k in human.items()}
def target(k):
 pref=dict(hips='Pelvis',spine='Spine',chest='Spine1',upperChest='Spine2',neck='Neck',head='Head')
 for side in ['right','left']:
  limbs=dict(UpperLeg='Thigh',LowerLeg='Calf',Foot='Foot',Toes='Toe0',Shoulder='Clavicle',UpperArm='UpperArm',LowerArm='Forearm',Hand='Hand')
  for n,f in enumerate(['Thumb','Index','Middle','Ring','Little']):
   for m,b in enumerate(['Proximal','Intermediate','Distal'] if n else ['Metacarpal','Proximal','Distal']):
    limbs[f+b]=f'Finger{n}{m}'
  pref.update({side+b:side[0].upper()+' '+name for b,name in limbs.items()})
 return next((b for b in rig if k in pref and b.startswith('NPC '+pref[k]+' [')),None)
direct={i:target(k) for i,k in human.items()}
def resolve(i):
 start=i
 while i is not None:
  if direct.get(i):return direct[i],'direct' if i==start else 'ancestor'
  i=parents.get(i)
 raise ValueError(('unmapped',start,nodes[start].get('name')))
def norm(row):
 r=dict(sorted(((b,float(x)) for b,x in row.items() if x>1e-7),key=lambda a:-a[1])[:4])
 assert r and np.isfinite(sum(r.values()))
 return {b:x/sum(r.values()) for b,x in r.items()}
def convert(d):
 ids=d['nodes'][d['joints']];w=d['weights']
 assert np.isfinite(w).all() and w.min()>=0
 used={int(i):resolve(int(i)) for i in np.unique(ids[w>0])}
 rows=[]
 for bones,weights in zip(ids,w):
  r={}
  for i,x in zip(bones,weights):
   if x>0:
    b=used[i][0];r[b]=r.get(b,0)+float(x)
  rows.append(norm(r))
 return rows,used
arms=np.array([(xyz['right'+k]+xyz['left'+k]*[-1,1,1])/2 for k in ('UpperArm','LowerArm','Hand')])
assert np.all(np.diff(arms[:,0])>0)
scale_body=108/arms[0,2]
factor=scale_body/86.77
arms*=factor
if __name__=='__main__':
 report={'human':{human[i]:b for i,b in direct.items()},'arms':arms.tolist(),'scale':scale_body,'meshes':{}}
 for f in D.glob('*.npz'):
  with np.load(f) as d:
   if 'nodes' not in d:continue
   rows,used=convert(d)
   err=max(abs(sum(r.values())-1) for r in rows)
   assert err<1e-6
   report['meshes'][f.stem]=dict(count=len(rows),error=err,bones={i:[nodes[i]['name'],*v] for i,v in used.items()})
   (HERE/(f.stem+'.weights.json')).write_text(json.dumps(rows))
 (HERE/'mapping.json').write_text(json.dumps(report,indent=2))
 print('direct',sum(bool(x) for x in direct.values()),len(human),'arms',arms,'vertices',sum(x['count'] for x in report['meshes'].values()))
 print({n:b for n,b,r in report['meshes']['Geo_Body_0']['bones'].values() if 'Arm' in n})
