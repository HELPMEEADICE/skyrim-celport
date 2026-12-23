from automap import *
def attach(folder,p,anchors,factor,skirt,fabric):
 out=[];shoes=[]
 trees={k:cKDTree(p[ix]) for k,(ix,_,_) in anchors.items()}
 for file in sorted(folder.glob('Geo_Body_*.npz')):
  if file.stem=='Geo_Body_0':continue
  with np.load(file) as d:
   src=d['v']*factor;src[:,:2]*=-1;t=d['t'];uv=d['uv'];image=int(d['image']);mat=j['materials'][int(d['mat'])]
  name='Layer'+file.stem.split('_')[-1]
  path='clothes/'+name+'.dds'
  img=Image.open(next((folder/'textures').glob(str(image)+'.*')))
  masked=mat.get('alphaMode','OPAQUE')!='OPAQUE'
  dds(img.convert('RGBA' if masked else 'RGB'),T/path)
  mode=(4844,int(255*mat.get('alphaCutoff',.5))) if masked else None
  by={}
  for r in islands(np.arange(len(src))[:,None].astype(float),t):
   q=src[np.unique(t[r])]
   owner=min(trees,key=lambda k:np.median(trees[k].query(q)[0]))
   by.setdefault(owner,[]).append(r)
  for key,parts in by.items():
   ix,tri=np.unique(t[np.concatenate(parts)],return_inverse=True)
   q=src[ix]
   if key=='Skirt':v,w=skirt(*q.T)
   else:
    ids,pos,rows=anchors[key]
    dist,near=trees[key].query(q,k=min(6,len(ids)))
    mix=1/(dist+.0001)**2;mix/=mix.sum(1,keepdims=True)
    v=q*86.77+((pos[near]-p[ids[near]]*86.77)*mix[:,:,None]).sum(1)
    w=[rows[i] for i in near[:,0]]
   dest=shoes if key=='Loafers' else out
   dest.append(shape(name+key,v,tri.reshape(-1,3),uv[ix],w,37 if dest is shoes else 32,fabric,paths={0:path},alpha=mode,double=True))
   print('attached',name,key,len(ix),'vertices',len(tri.reshape(-1,3)),'faces')
 return out,shoes
