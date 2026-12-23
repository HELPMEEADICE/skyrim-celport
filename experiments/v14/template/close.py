from automap import *
def parts(raw):
 if raw:
  for file in sorted(D.glob('*.npz')):
   if 'hair' in file.stem.lower():continue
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
 pix=np.full((300,330,3),193,'u1')
 owner=np.zeros(pix.shape[:2],np.uint16);names=["background"]
 z=np.full(pix.shape[:2],-100.)
 for p,t,u,path in parts(raw):
   if not raw and path.stem in ("Hair","Strands","RevueHairAcc"):continue
   t=t[(p[t,2].min(1)<121)&(p[t,2].max(1)>107)]
   if raw:path,mode=path
   names.append(path.name)
   im=np.asarray(Image.open(path).convert('RGBA'))
   if raw and mode=='OPAQUE':im=im.copy();im[:,:,3]=255

   if side!=0:p=p@np.array([[np.cos(side),np.sin(side),0],[-np.sin(side),np.cos(side),0],[0,0,1]])
   side0=side
   co=p[:,[0,2]]*[-24,-24]+[165,2880]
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
    hit[hit]=color[:,3]>80;color=color[color[:,3]>80];pix[j:l,i:r][hit]=color[:,:3];z[j:l,i:r][hit]=dep[hit];owner[j:l,i:r][hit]=len(names)-1
 roi=pix[120:280,65:265].astype(int)
 mask=(roi.min(2)>215)&(np.ptp(roi,axis=2)<17)
 from collections import Counter
 print('collar visible white pixels', 'VRM' if raw else 'NIF',side,Counter(names[k] for k in owner[120:280,65:265][mask]))
 return pix


Image.fromarray(np.vstack([np.hstack([render(raw,ang) for ang in (0,1.1,-1.1,np.pi)]) for raw in (True,False)])).save(HERE/'close.png')
