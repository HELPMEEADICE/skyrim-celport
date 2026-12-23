from pathlib import Path
import json,sys
base=Path(__file__).resolve().parent
__file__=str(base/'Gakumas_Mod/src/Actor/pipeline.py')
exec((base/'template/pipeline.py').read_text('utf8'))
def profile(v,t):
 a=v[t];b=np.roll(a,1,axis=1)
 result=[]
 for z in np.arange(105,110.1,.5):
  sel=(a[:,:,2]<=z)&(b[:,:,2]>z)
  x,y=a[sel],b[sel]
  xx=x[:,0]+(y[:,0]-x[:,0])*(z-x[:,2])/(y[:,2]-x[:,2])
  result.append([-min(xx),max(xx)])
 return np.array(result)
def reference():
 import struct
 from scipy.spatial.transform import Rotation
 with open(base/'Gakumas_Mod/source.vrm','rb') as f:
  f.seek(12);length,kind=struct.unpack('<II',f.read(8));assert kind==0x4e4f534a
  doc=json.loads(f.read(length).rstrip(b'\x00 '))
 nodes=doc['nodes'];parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
 def pos(i):
  p=np.array([0.,0.,0.,1.])
  while i is not None:
   node=nodes[i]
   if 'matrix' in node:p=np.array(node['matrix']).reshape(4,4).T@p
   else:p[:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).apply(p[:3]*node.get('scale',[1]*3))+node.get('translation',[0]*3)
   i=parents.get(i)
  return p
 bones=doc['extensions']['VRMC_vrm']['humanoid']['humanBones']
 a,b,c,d=[pos(bones[side+k]['node']) for k in ('UpperArm','Foot') for side in ('left','right')]
 ratio=2*abs(a[0]-b[0])/(a[1]+b[1]-c[1]-d[1])
 l,r,f,g=[next(m[:3,3] for n,m in rig.items() if n.startswith('NPC '+side+' '+k+' [')) for k in ('UpperArm','Foot') for side in 'LR']
 return ratio, (ratio*(l[2]+r[2]-f[2]-g[2])/2-abs(l[0]-r[0]))/2
def measure():
 proportion,dx=reference()
 out=[];issues=[]
 for wt in (0,1):
  before=base/f'before_{wt}.nif';after=M/'clothes'/f'RevueOutfit_{wt}.nif'
  x,t,uv,*_=known(before,'RevueJacket');y,f,uu,*_=known(after,'RevueJacket')
  assert np.array_equal(t,f) and np.array_equal(uv,uu)
  a,b=profile(x,t),profile(y,f)
  # Keep a second, immutable reference across all post-build edits.
  v0,t0,*_=known(base/f'initial_{wt}.nif','RevueJacket')
  initial=profile(v0,t0)
  drift=np.abs(a.mean(0)-initial.mean(0))
  if not np.isfinite(drift).all() or np.max(drift)>max(1.0,abs(dx)):
   issues.append('baseline changed more than one shoulder displacement; check stray sleeves')
  ratio=b.mean(0)/a.mean(0)
  shift=np.linalg.norm(x-y,axis=1)
  protected=(x[:,2]<89)|(abs(x[:,0])<5.2)
  edge=np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])
  dist=lambda q:np.linalg.norm(q[edge[:,0]]-q[edge[:,1]],axis=1)
  orig=dist(x);r=dist(y)[orig>.04]/orig[orig>.04]
  q=np.percentile(r,[.5,99.5])
  row=dict(initial=initial.sum(1).mean(),baseline_drift=drift.tolist(),source_ratio=proportion,offset=dx,target=a.sum(1).mean()+2*dx,weight=wt,before=float(a.sum(1).mean()),after=float(b.sum(1).mean()),side_ratio=ratio.tolist(),protected=float(shift[protected].max()),stretch=q.tolist())
  print('shoulder',row)
  out.append(row)
  if not np.all(np.abs((b-a).mean(0)-dx)<=.25):issues.append('VRM shoulder target missed')
  if row['protected']>.025:issues.append('collar or lower sleeve moved')
  if q[0]<.64 or q[1]>1.32:issues.append('local distortion')
 (base/'shoulders.json').write_text(json.dumps(out,indent=2))
 return issues
def draw(file):
 v,t,uv,*_=known(file,'RevueJacket')
 im=np.array(Image.open(T/'clothes/School.dds').convert('RGB'))
 pix=np.full((232,544,3),193,'u1');depth=np.full(pix.shape[:2],-1e5)
 co=v[:,[0,2]]*[-12,-12]+[272,1380]
 for tri in t[(v[t,2].max(1)>95)&(v[t,2].min(1)<116)]:
  a,b,c=co[tri];b=b-a;c=c-a;det=b[0]*c[1]-b[1]*c[0]
  if det>=-1e-6:continue
  i,j=np.maximum(co[tri].min(0).astype(int),0);r,l=np.minimum(co[tri].max(0).astype(int)+1,pix.shape[1::-1])
  if r<=i or l<=j:continue
  y,x=np.ogrid[j:l,i:r];s=((x-a[0])*c[1]-(y-a[1])*c[0])/det;h=((y-a[1])*b[0]-(x-a[0])*b[1])/det
  weights=np.stack([1-s-h,s,h],2)
  z=weights@v[tri,1];hit=(weights.min(2)>=0)&(z>depth[j:l,i:r])
  if not hit.any():continue
  pix[j:l,i:r][hit]=im[tuple(((weights[hit]@uv[tri][:,::-1]%1)*im.shape[:2]).astype(int).T)]
  depth[j:l,i:r][hit]=z[hit]
 return pix
if __name__=='__main__':
 issues=measure()
 if 'render' in sys.argv:
  Image.fromarray(np.hstack([draw(base/'before_1.nif'),draw(M/'clothes/RevueOutfit_1.nif')])).save(HERE/'shoulders.png')
 print('shoulder test',issues)
 sys.exit(bool(issues))
