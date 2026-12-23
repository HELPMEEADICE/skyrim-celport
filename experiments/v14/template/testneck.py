from probe import *
from scipy.spatial.transform import Rotation
p,t,u,w,n=known(M/'head/Head.nif')
off=len(p)-790
pre=t[t.max(1)<off]
start=int(pre[-1].min())
while True:
 nxt=int(pre[pre.max(1)>=start].min())
 if nxt==start:break
 start=nxt
f=t[t.min(1)>=start]
assert start<off and off-start>=35
ds=tri_data(M/'head/Head.tri')[3]
neck=next(k for k in rig if k.startswith('NPC Neck ['))
print('neck pivot',rig[neck][:3,3])
def area(v):
 a,b,c=v[f].transpose(1,0,2)
 return np.cross(b-a,c-a)
normal=area(p)
print(f[(normal[:,:2]*(p[f].mean(1)[:,:2]+[0,2])).sum(1)<0]-off);print('rest reversed',np.sum((normal[:,:2]*(p[f].mean(1)[:,:2]+[0,2])).sum(1)<0))
for wt in (0,1):
 v=p+(1-wt)*ds['SkinnyMorph']
 for yaw,pitch in [(0,0),(45,0),(-45,0),(0,20),(0,-20)]:
  h=rig[HEAD][:3,3];r=Rotation.from_euler('zx',[yaw,pitch],degrees=True)
  q=v+np.array([row.get(HEAD,0) for row in w])[:,None]*(r.apply(v-h)+h-v)
  a=area(q)
  assert ((a*normal).sum(1)>0).all()
  print(wt,yaw,pitch,int(((a*normal).sum(1)<=0).sum()),np.min(np.linalg.norm(a,axis=1)).round(6))
print('top UV',u[start:off-29].mean(0))
print('neck base',p[-26:][:3])



assert ((normal[:,:2]*(p[f].mean(1)[:,:2]+[0,2])).sum(1)>0).all()
from collections import Counter
idx=np.unique(p.round(4),axis=0,return_inverse=True)[1].ravel()
e=Counter((a,b) for tri in idx[t] for a,b in zip(tri,np.roll(tri,1)))
print('boundary edges incl. body seam',sum(e[a,b]!=1 or e[b,a]!=1 for tri in idx[f] for a,b in zip(tri,np.roll(tri,1))))
pairs=np.array(list(cKDTree(p).query_pairs(.0001)))
pairs=pairs[pairs[:,1]>=start]
for k,d in ds.items():
 err=abs(d[pairs[:,0]]-d[pairs[:,1]]).max()
 assert err<.001,(k,err)
print('morphs',len(ds),'duplicates',len(pairs))

boundary={tuple(sorted((a,b))) for tri in idx[f] for a,b in zip(tri,np.roll(tri,1)) if e[a,b]!=1 or e[b,a]!=1}
assert len(boundary)==26 and {x for edge in boundary for x in edge}==set(idx[-26:])
for i,j in pairs:
 assert w[i]==w[j],(i,j,w[i],w[j])
print('PASS neck')
