from probe import *
from scipy.spatial.transform import Rotation
import json
def joint(sign,kind):
 return next(k for k in rig if k.startswith('NPC '+('R' if sign>0 else 'L')+' '+kind+' ['))
def pose(p,w,angles):
 out=p.copy()
 for sign in (-1,1):
  axes=[joint(sign,k) for k in ['Clavicle','UpperArm','Forearm']]
  pivot=[rig[k][:3,3] for k in axes]
  groups=np.zeros((len(w),3))
  for i,row in enumerate(w):
   for key,r in row.items():
    if not key.replace("CME ","NPC ").startswith('NPC '+('R' if sign>0 else 'L')+' '):continue
    if key==axes[0]:groups[i,0]+=r
    elif 'upperarm' in key.lower():groups[i,1]+=r
    elif any(k in key for k in ['Forearm','Hand','Finger']):groups[i,2]+=r
  parent=np.eye(3)
  for j in [0,1,2]:
   rot=Rotation.from_euler('x' if j==2 else 'y',angles[j]*(1 if j==2 else -sign),degrees=True).as_matrix()
   delta=(p-pivot[j])@(rot-np.eye(3)).T@parent.T
   parent=parent@rot
   out+=delta*groups[:,j:].sum(1)[:,None]
 return out
def get(weight):
 for part in ['clothes/RevueOutfit','body/femalehands']:
  file=M/(part+'_'+str(weight)+'.nif')
  for sh in source(file)[1]['shapes']:
   name=sh['name']
   if 'Outline' in name or 'Skirt' in name or 'Shorts' in name:continue
   p,t,u,w,_=known(file,name)
   yield name,p,t,u,w,np.asarray(Image.open(B/sh['textures'][0]).convert('RGBA'))
tests=[(0,0,0),(10,45,0),(4,12,78),(12,65,56),(6,32,95),(0,-11,48),(15,72,10)]
def draw(parts,angles,angle,sg):
 sz=840
 pix=np.full((sz,sz,3),186,'u1')
 dep=np.full((sz,sz),-1e5)
 ids=np.zeros((sz,sz),int)
 for name,p,t,u,w,im in parts:
  q=pose(p,w,angles)
  sideview=angle!=0
  q=q@Rotation.from_euler('z',angle,degrees=True).as_matrix().T
  co=q[:,[0,2]]*[-6.0,-6.0]+[420,148*6]
  if name=="BaseSkin":t=t[p[t,2].max(1)>68]
  t=t[(co[t,0].max(1)>0)&(co[t,0].min(1)<sz)&(co[t,1].max(1)>0)&(co[t,1].min(1)<sz)]
  for tri in t:
   a,b,c=co[tri];b=b-a;c=c-a;det=b[0]*c[1]-b[1]*c[0]
   if det>=-1e-6:continue
   i,j=np.maximum(co[tri].min(0).astype(int),0);r,l=np.minimum(co[tri].max(0).astype(int)+1,sz)
   if r<=i or l<=j:continue
   y,x=np.ogrid[j:l,i:r]
   s=((x-a[0])*c[1]-(y-a[1])*c[0])/det;h=((y-a[1])*b[0]-(x-a[0])*b[1])/det
   v=np.stack([1-s-h,s,h],2);d=v@q[tri,1];hit=(v.min(2)>=0)&(d>dep[j:l,i:r])
   if not hit.any():continue
   color=im[tuple(((v[hit]@u[tri][:,::-1]%1)*im.shape[:2]).astype(int).T)]
   hit[hit]=color[:,3]>80;pix[j:l,i:r][hit]=color[color[:,3]>80,:3];dep[j:l,i:r][hit]=d[hit];ids[j:l,i:r][hit]=1 if name=='RevueJacket' else 2
 return pix[42:530,18:822]
def score():
 stats={}
 for weight in [0,1]:
  parts=list(get(weight))
  if weight==1 and not (HERE/'fast.flag').exists():
   views=[draw(parts,test,0,1) for test in tests[:4]]
   sideviews=[draw(parts,test,56,1) for test in tests[4:6]]
   Image.fromarray(np.hstack(sideviews)).save(HERE/'check.png')
   Image.fromarray(np.hstack([views[0],views[1]])).save(HERE/"pair.png")
   Image.fromarray(np.vstack([np.hstack(views[:2]),np.hstack(views[2:])])).save(HERE/'motion.png')
  for name,p,t,u,w,im in parts:
   if name!='RevueJacket':continue
   edges=np.unique(np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[0,2]]]),axis=1),axis=0)
   edges=edges[(abs(p[edges,0]).min(1)>9)&(p[edges,2].min(1)>69)]
   length=lambda q:np.linalg.norm(q[edges[:,0]]-q[edges[:,1]],axis=1)
   L=length(p)
   stats[str(weight)]={'clavicle_vertices':sum(any('Clavicle' in k for k in r) for r in w)}
   for test in tests[1:]:
    q=pose(p,w,test);ratio=length(q)[L>.15]/L[L>.15]
    stats[str(weight)][str(test)]=[round(float(x),4) for x in np.percentile(ratio,[1,99,100])]
 print(stats)
 (HERE/'motion.json').write_text(json.dumps(stats,indent=2))
score()
