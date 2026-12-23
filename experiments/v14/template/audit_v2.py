from automap import *
def parts(raw):
 if raw:
  for file in sorted(D.glob('*.npz')):
   d=dict(np.load(file));p=d['v']*scale_body;p[:,:2]*=-1
   mat=j['materials'][int(d['mat'])]
   yield p,d['t'],d['uv'],(next((D/'textures').glob(str(int(d['image']))+'.*')),mat.get('alphaMode','OPAQUE'))
 else:
  for file in list((M/'head').glob('*.nif'))+[M/'clothes/RevueHairAcc.nif',M/'clothes/RevueOutfit_1.nif',M/'clothes/RevueShoes_1.nif',M/'body/femalehands_1.nif']:
   for sh in source(file)[1]['shapes']:
    name=sh['name']
    if 'Outline' in name:continue
    p,t,u,*_=known(file,name)
    yield p,t,u,B/sh['textures'][0]
def render(raw,side):
 pix=np.full((740,340,3),193,'u1')
 z=np.full(pix.shape[:2],-100.)
 for p,t,u,path in parts(raw):
   if raw:path,mode=path
   im=np.asarray(Image.open(path).convert('RGBA'))
   if raw and mode=='OPAQUE':im=im.copy();im[:,:,3]=255

   if side!=0:p=p@np.array([[np.cos(side),np.sin(side),0],[-np.sin(side),np.cos(side),0],[0,0,1]])
   side0=side
   co=p[:,[0,2]]*[-5,-5]+[pix.shape[1]/2,720]
   for tri in t:
    a,b,c=co[tri];b=b-a;c=c-a;det=b[0]*c[1]-b[1]*c[0]
    if (abs(det) if raw else -det)<1e-6:continue
    i,j=np.maximum(co[tri].min(0).astype(int),0);r,l=np.minimum(co[tri].max(0).astype(int)+1,pix.shape[1::-1])
    if r<=i or l<=j:continue
    y,x=np.ogrid[j:l,i:r]
    s=((x-a[0])*c[1]-(y-a[1])*c[0])/det;h=((y-a[1])*b[0]-(x-a[0])*b[1])/det
    v=np.stack([1-s-h,s,h],2)
    dep=(v@p[tri,1]);hit=(v.min(2)>=0)&(dep>z[j:l,i:r])
    if not hit.any():continue
    color=im[tuple(((v[hit]@u[tri][:,::-1]%1)*im.shape[:2]).astype(int).T)]
    hit[hit]=color[:,3]>80;color=color[color[:,3]>80];pix[j:l,i:r][hit]=color[:,:3];z[j:l,i:r][hit]=dep[hit]
 return pix

import json
from scipy.ndimage import label,binary_fill_holes
def audit():
 imgs=[]
 m={}
 for i,angle in enumerate([0, np.pi/2, np.pi,-np.pi/2]):
  ref=HERE/f'vrm{i}.png'
  if not ref.exists():Image.fromarray(render(True,angle)).save(ref)
  raw=np.array(Image.open(ref))
  mod=render(False,angle)
  imgs.extend([raw,mod])
  fg=(mod!=193).any(axis=2)
  holes=binary_fill_holes(fg)&~fg
  a,n=label(holes)
  # Ignore closed space between legs or between arms and torso
  sizes=[int((a==j).sum()) for j in range(1,n+1) if np.any(a[140:310,103:237]==j)]
  m['hole'+str(i)]=max(sizes,default=0)
  if i==0:
   for name,im in [('vrm',raw),('nif',mod)]:
    c=im.astype(float)
    # Detect lower edge from silhouette width contraction, independent of colour.
    fg0=(c!=193).any(2)[:,70:270]
    width=fg0.sum(1).astype(float)
    score=np.convolve(width,np.r_[np.ones(6),-np.ones(6)],'same')
    j=int(np.argmin(score[335:480]))+335
    m[name+'_hem']=j if score[j]<-90 else None
   m['hem_diff']=abs(m['vrm_hem']-m['nif_hem']) if m['vrm_hem'] and m['nif_hem'] else None
  if i in [1,3]:
   m['profile'+str(i)]=float(np.mean(abs(((raw!=193).any(2)).sum(1)[190:300]-fg.sum(1)[190:300])))
 Image.fromarray(np.vstack([np.hstack(imgs[:4]),np.hstack(imgs[4:])])).save(HERE/'audit.png')
 for part in ['RevueOutfit','RevueShoes','1stpersonRevueOutfit']:
  aa,bb=[M/'clothes'/(part+'_'+str(i)+'.nif') for i in (0,1)]
  names=lambda p:[s['name'] for s in source(p)[1]['shapes']]
  assert names(aa)==names(bb)
  for name in names(aa):
   v,t,*_=known(aa,name);w,f,*_=known(bb,name)
   assert v.shape==w.shape and np.array_equal(t,f) and np.isfinite(v).all() and np.isfinite(w).all()
 for idx in (0,1):
  file=M/'clothes'/f'RevueOutfit_{idx}.nif'
  m['lower_shapes'+str(idx)]=names(file)
 m['topology']=True
 (HERE/'metrics.json').write_text(json.dumps(m,indent=2))
 print(m)
audit()
