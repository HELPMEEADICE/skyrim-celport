"""Check neck chain attachments on exported NIFs, using original UV triangle correspondences."""
def verify(folder,scale,mesh,known,check):
 import numpy as np
 from scipy.spatial import cKDTree
 from scipy.sparse import csr_matrix
 from scipy.sparse.csgraph import connected_components
 from scipy.spatial.distance import pdist
 with np.load(folder/'Geo_Body_0.npz') as source:
  points=source['v']*scale
  t=source['t'];uv=source['uv']
  labels=source['bones'][source['joints'][:,0]]
 g=csr_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),shape=(len(points),)*2)
 count,component=connected_components(g,directed=False)
 rings=[];parts=[]
 for idx in np.unique(component[labels=='Neck']):
  ids=np.where(component==idx)[0]
  if len(ids)<4 or np.mean(labels[ids]=='Neck')<.8:continue
  q=points[ids];span=np.ptp(q,0)
  if span[0]>3 and span[1]>3 and span[2]<.7*span[0] and q[:,0].min()<0<q[:,0].max():rings.append(ids)
  else:parts.append(ids)
 if not rings:
  print('no separate neck ring');return
 band=np.concatenate(rings)
 radius=np.ptp(points[band,0])/2
 tree=cKDTree(points[band])
 pendants=[ids for ids in parts if np.linalg.norm(np.ptp(points[ids],0))<radius and tree.query(points[ids])[0].min()<radius*.25]
 for wt in (0,1):
  v,f,u,*_=known(mesh/'clothes'/f'RevueOutfit_{wt}.nif','RevueJacket')
  graph=csr_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,axis=1).ravel())),shape=(len(v),)*2)
  n,part=connected_components(graph,directed=False)
  bysize={}
  for k in range(n):
   idx=np.flatnonzero(part==k)
   bysize.setdefault(len(idx),[]).append(idx)
  def match(ids):
   # piece() emits sorted source indices; use normalized topology as well as UV.
   out=[]
   for c in np.unique(component[ids]):
    sub=np.flatnonzero(component==c)
    srcfaces=np.searchsorted(sub,t[component[t[:,0]]==c])
    canonical=lambda a:sorted(map(tuple,np.sort(a,axis=1)))
    hits=[j for j in bysize.get(len(sub),[]) if np.max(abs(u[j]-uv[sub]))<.001 and canonical(np.searchsorted(j,f[part[f[:,0]]==part[j[0]]]))==canonical(srcfaces)]
    if len(hits)==1:out.extend(zip(sub,hits[0]))
   if not out:return np.array([],int),np.array([],int)
   return np.array(out).T
  a,b=match(band)
  check(len(b)>.5*len(band),'neck accessory ring UV missing or ambiguous')
  if not len(b):continue
  ring=cKDTree(v[b])
  print('neck ring exported',wt,len(b),'width',np.ptp(v[b,0]))
  for ids in pendants:
   i,j=match(ids)
   check(len(i)>.5*len(ids),'neck accessory clasp UV missing or ambiguous')
   if len(i)<2:continue
   gap=ring.query(v[j])[0].min()
   error=abs(pdist(v[j])-pdist(points[i])).max()
   print('neck accessory',wt,len(i),'clasp width',np.ptp(v[j,0]),'original',np.ptp(points[i,0]),'max size error',error,'gap',gap)
   check(error<.02*radius and gap<max(.12*radius,tree.query(points[i])[0].min()+.05*radius),'neck accessory detached or stretched')
