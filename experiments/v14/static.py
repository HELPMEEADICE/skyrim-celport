# Static deformations independent of motion weights. Read only NIF and exported VRM.
from pathlib import Path
import sys,json
base=Path.cwd()
__file__=str(base/'Gakumas_Mod/src/Actor/pipeline.py')
exec((base/'template/pipeline.py').read_text('utf8'))
d=np.load(HERE.parent/'extracted_vrm'/ID/'Geo_Body_0.npz')
p=d['v']*json.loads((HERE/'mapping.json').read_text())['scale']
p[:,:2]*=-1
def key(x):return tuple(np.rint(x.ravel()*1e4).astype(int).tolist())
lookup={key(d['uv'][tri]):tri for tri in d['t']}
for name in ('RevueJacket','RevueSkirt','RevueLoafers'):
 try:v,t,u,*_=known(M/'clothes/RevueOutfit_1.nif',name)
 except Exception:continue
 print(name,'A-pose extrema',v.min(0).round(2),v.max(0).round(2))
 pairs=[(tri,lookup[key(u[tri])]) for tri in t if key(u[tri]) in lookup]
 if not pairs: continue
 a,b=np.array(pairs).transpose(1,0,2)
 length=lambda x:np.linalg.norm(x-np.roll(x,1,axis=1),axis=2)
 r=length(v[a])/np.maximum(.15,length(p[b]))
 for i in np.argsort(r.max(1))[-2:]:
  print('static edge ratio',round(r[i].max(),1),'VRM',p[b[i]].round(1).tolist(),'NIF',v[a[i]].round(1).tolist())
# Bone and geometry checks before pose. Detect component splits from height-only blends.
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
t=d['t']
g=csr_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),shape=(len(p),len(p)))
_,ids=connected_components(g,directed=False)
m=json.loads((HERE/'Geo_Body_0.weights.json').read_text())
ar=np.array(json.loads((HERE/'mapping.json').read_text())['arms'])*86.77
print('T-pose elbow wrist x',ar[1:,0],'normalized to game units; unit scale=86.77')
for i in np.unique(ids):
 idx=np.where(ids==i)[0];q=p[idx]
 if q[:,0].min()<ar[1,0] or len(idx)<10:continue
 arm=np.mean([sum(w for k,w in m[j].items() if any(n in k for n in ['Forearm','Hand','Finger'])) for j in idx])
 if q[:,2].min()<ar[0,2]-.06*86.77:
  print('distal island',i,len(idx),np.unique(d['bones'][d['joints'][idx,0]])[:8],'forearm+hand mean weight',round(arm,3),'source normalized bounds',(q.min(0)/86.77).round(3),(q.max(0)/86.77).round(3))
stats=json.loads((HERE/'motion.json').read_text())
rows=[v for w in stats.values() for v in w.values() if isinstance(v,list)]
print('HARD GATE motion.json 12 poses, min > .5 max < 2.5, observed',min(r[0] for r in rows),max(r[2] for r in rows),'static edge comparison above is diagnostic only.')
