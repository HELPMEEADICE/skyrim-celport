from pathlib import Path
import sys
base=Path(__file__).resolve().parent
root=base
__file__=str(root/'Gakumas_Mod/src/Actor/pipeline.py')
identity=(root/'Gakumas_Mod/actor.txt').read_text().strip();assert identity.isascii() and identity.isalpha()
exec((base/'template/pipeline.py').read_text('utf8').replace("ID=(HERE.parents[1]/'actor.txt').read_text().strip()","ID="+repr(identity)))
issues=[]
def check(ok,msg):
 if not ok:issues.append(msg)
d=HERE.parent/'extracted_vrm'/ID
m=json.loads((HERE/'mapping.json').read_text())
check(all(m['human'].values()) and all(x['error']<1e-6 for x in m['meshes'].values()),'bone mapping incomplete')
def readtex(path,mode):
 with Image.open(path) as im:
  im.load()
  return np.asarray(im.convert(mode).resize((96,96)),float)
def texid(name):
 with np.load(d/(name+'.npz')) as a:return int(a['image'])
hair=texid('Geo_Hair_0')
props=[texid(f.stem) for f in sorted(d.glob('Geo_HairProp_*.npz'))]
strand=next((x for x in props if x!=hair),props[0])
refs={'Hair':hair,'Eyes':texid('_CombinedFaceMesh_6_0'),'FaceParts':texid('_CombinedFaceMesh_8_0'),'School':texid('Geo_Body_0'),'Strands':strand}
for name,index in refs.items():
 path=T/('clothes' if name=='School' else 'head')/(name+'.dds')
 mode='RGBA' if name=='Strands' else 'RGB'
 delta=np.abs(readtex(next((d/'textures').glob(str(index)+'.*')),mode)-readtex(path,mode))
 errors=delta.mean((0,1)).round(3)
 print(name,index,errors)
 check(max(errors)<12,f'{name} texture mismatch VRM image {index} channel MAE {errors}')
count=0;links=set();tris={};hairfaces=0
for file in [*sorted((M/'head').glob('*.nif')),*sorted((M/'clothes').glob('*.nif'))]:
 for sh in source(file)[1]['shapes']:
  name=sh['name'];label=file.name+'/'+name
  v,f,uv,w,n=known(file,name);count+=1
  check(len(f)>0 and f.min()>=0 and f.max()<len(v) and len(v)==len(uv)==len(w) and all(np.isfinite(x).all() for x in [v,uv]),label+' geometry/UV invalid')
  check(all(1<=len(r)<=4 and abs(sum(r.values())-1)<.002 and min(r.values())>0 and set(r)<=set(rig) for r in w),label+' skin invalid')
  area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
  check((area<1e-8).mean()<.02,label+' collapsed triangles')
  for ref in sh['textures']:
   if not ref:continue
   path=(B/ref).resolve()
   check(path.is_relative_to(B) and path.is_file() and path.suffix.lower()=='.dds',label+' missing '+ref)
   if path.is_relative_to(B) and path.is_file() and path not in links:
    with open(path,'rb') as stream:check(stream.read(4)==b'DDS ',ref+' invalid DDS')
    links.add(path)
  if name in [ID+'Hair',ID+'HairBase',ID+'HairGlow','RevueHairAcc']:hairfaces+=len(f)
  expect={'RevueJacket':'School','RevueSkirt':'School','RevueHairAcc':'Hair',ID+'Hair':'Hair',ID+'HairBase':'Hair',ID+'HairGlow':'Strands',ID+'Eyes':'Eyes'}.get(name)
  if expect:check(Path(sh['textures'][0]).stem==expect,label+' diffuse should be '+expect)
  if file.stem.endswith(('_0','_1')):
   key=(file.stem[:-2],name)
   if key in tris:
    k,g=tris[key];check(len(v)==k and np.array_equal(f,g),label+' paired topology')
   else:tris[key]=(len(v),f)
sourcefaces=sum(len(np.load(path)['t']) for path in d.glob('Geo_Hair*.npz'))
print('hair incl accessory triangles',hairfaces,sourcefaces)
check(hairfaces==sourcefaces,'preserve every Geo_Hair and Geo_HairProp primitive including accessories')
print('shapes',count,'textures',len(links))
from collections import Counter
from scipy.spatial import cKDTree
p,t,*_=known(M/'head/Head.nif')
# bridge is a separate UV island connected by identical point positions
last=len(p)-790
start=int(t[(t<last).all(1)][-1].min())
sel=t[(t<last).all(1)]
while True:
 n=int(sel[sel.max(1)>=start].min())
 if n==start:break
 start=n
surface=t[t.max(1)<start];bridge=t[(t.min(1)>=start)&(t.max(1)<last)]
print('base',start,'bridge',last-start,len(bridge))
near=cKDTree(p[:start]).query(p[start:last])[0]<1e-4
print('upper',near.sum(),'lower',(~near).sum())
rep=cKDTree(p).query_ball_tree(cKDTree(p),1e-4)
ix=np.array([min(i) for i in rep])
def edges(f):
 return Counter(tuple(sorted((ix[a],ix[b]))) for tr in f for a,b in zip(tr,np.roll(tr,1)))
surf=edges(surface)
top=[e for e,count in edges(bridge).items() if count==1 and max(e)<start]
print('upper bridge edges by # adjacent face triangles',Counter(surf[e] for e in top))
check(len(top)==near.sum()>=6 and all(surf[e]==1 for e in top),'neck bridge must join true boundary')
for i in (0,1):
 v,f,u,w,n=known(M/'clothes'/f'RevueOutfit_{i}.nif','RevueJacket')
 print(i,len(w),max(len(r) for r in w),max(abs(sum(r.values())-1) for r in w),sum(any('Clavicle' in b for b in r) for r in w))
 assert all(1<=len(r)<=4 and abs(sum(r.values())-1)<.001 and min(r.values())>0 and set(r)<=set(rig) for r in w)
 assert any('Clavicle' in b for r in w for b in r)
metrics=json.loads((HERE/'metrics.json').read_text())
check(metrics['topology'] and max(metrics['profile1'],metrics['profile3'])<25,'check missing silhouette or layer')
motion=json.loads((HERE/'motion.json').read_text())
ratios=[x for g in motion.values() for x in g.values() if isinstance(x,list)]
assert len(ratios)==12 and max(x[2] for x in ratios)<2.5 and min(x[0] for x in ratios)>.5
print('pose stretch',max(x[1] for x in ratios),max(x[2] for x in ratios))

from visual import evaluate
bands=evaluate(HERE/'audit.png')
print('leg color outliers (view,y,RGB mean difference)',bands)
check(len(bands)<4 and not any(b[0]=='skin' for b in bands),'leg color differs from source in multiple bands, verify sock length and source material')
with np.load(d/'Geo_Body_0.npz') as src:
 joints=src['bones'][src['joints']]
 finger=np.char.find(joints.astype(str),'Hand')>=0
 distal=np.char.endswith(joints.astype(str),'3')
 ids=np.where(((finger&distal)&(src['weights']>.05)).any(1))[0]
 uvsrc=src['uv'][ids]
for i in (0,1):
 file=M/'clothes'/f'RevueOutfit_{i}.nif'
 basev=known(M/'body'/f'femalebody_{i}.nif','BaseSkin')[0]
 hv=known(M/'body'/f'femalehands_{i}.nif')[0]
 seam=basev[cKDTree(hv).query(basev)[0]<.001]
 skin=known(file,'BaseSkin')[0]
 gap=cKDTree(skin).query(seam)[0]
 print('wrist anchors',i,len(seam),'missing',int((gap>.001).sum()))
 check(len(seam)>0 and max(gap)<.001,'wrist seam missing')
 jv,jt,ju,*_=known(file,'RevueJacket')
 if i==0:
  from scipy.sparse import csr_matrix
  from scipy.sparse.csgraph import connected_components
  with np.load(d/'Geo_Body_0.npz') as src:
   vv,tt,uu=src['v'],src['t'],src['uv']
   g=csr_matrix((np.ones(tt.size),(tt.ravel(),np.roll(tt,1,axis=1).ravel())),shape=(len(vv),)*2)
   _,labels=connected_components(g,directed=False)
   tree=cKDTree(ju)
   for group in np.unique(labels):
    indices=np.flatnonzero(labels==group)
    if len(indices)<70 or abs(vv[indices,0]).min()<.43:continue
    match=int((tree.query(uu[indices])[0]<.0006).sum())
    ishand=np.isin(indices,ids).sum()>20
    print('source component',int(group),'palm' if ishand else 'accessory/cuff',match,'/',len(indices))
    if ishand:check(match<.01*len(indices),'original palm remains in jacket')
    elif abs(vv[indices,0]).max()>.52:check(match>=.98*len(indices),'cuff geometry clipped')
 if len(uvsrc):
  hits=int((cKDTree(ju).query(uvsrc)[0]<1e-4).sum())
  print('source fingertip UV hits',hits)
  check(hits<=max(3,.05*len(uvsrc)),'VRM finger geometry remains in jacket')
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
d=HERE.parent/'extracted_vrm'/ID
m=json.loads((HERE/'mapping.json').read_text())
with np.load(d/'Geo_Body_0.npz') as src:
 v=src['v']*m['scale']/86.77;t=src['t'];u=src['uv']
g=csr_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),shape=(len(v),)*2)
_,lab=connected_components(g,directed=False)
# Validate every source island below the neck, regardless of garment type and colour.
for wt in (0,1):
 pool=[]
 for part in ['Outfit','Shoes']:
  f=M/'clothes'/f'Revue{part}_{wt}.nif'
  for sh in source(f)[1]['shapes']:
   name=sh['name']
   if 'Outline' not in name and Path(sh['textures'][0]).stem=='School':
    pool.append(known(f,name)[2])
 tree=cKDTree(np.vstack(pool))
 missing=tree.query(u)[0]>.0006
 count=lost=0
 for label in np.unique(lab):
  ii=np.flatnonzero(lab==label)
  if not len(ii) or v[ii,2].max()>1.19:continue
  count+=len(ii);lost+=int(missing[ii].sum())
  check(not missing[ii].any(),f'component {label} lost {missing[ii].sum()}/{len(ii)} UV at weight {wt} z={v[ii,2].min():.3f}..{v[ii,2].max():.3f}')
 print('source garment UV missing',wt,lost,'of',count)
check(metrics['hem_diff'] is None or metrics['hem_diff']<14,'visible hem differs by 14 pixels or more')

exec((base/'accessories.py').read_text('utf8'))
exec((base/'collar.py').read_text('utf8'))
from footwear_review import inspect as compare_shoes
for view,err in compare_shoes(HERE/'boots.png').items():
 print('footwear aligned rows',view,err)
 check(err['missing']<=6 and err['mae']<16 and err['p95']<40,f'{view} shoe or stocking mismatch, check pattern and exposed skin')
from jewelry_check import verify
verify(HERE.parent/'extracted_vrm'/ID,json.loads((HERE/'mapping.json').read_text())['scale'],M,known,check)
print('FAIL' if issues else 'PASS',issues)
if issues:sys.exit(1)
