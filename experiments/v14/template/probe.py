from pipeline import *
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
D=HERE.parent/'extracted_vrm'/ID
def islands(v,t):
 _,idx=np.unique(v.round(5),axis=0,return_inverse=True);idx=idx.reshape(-1);a=idx[t]
 g=csr_matrix((np.ones(t.size),(a.ravel(),np.roll(a,1,axis=1).ravel())),shape=(idx.max()+1,)*2)
 n,l=connected_components(g,directed=False)
 y=l[a[:,0]]
 return sorted([np.where(y==i)[0] for i in np.unique(y)],key=len,reverse=True)
def data(k):return dict(np.load(D/(('_CombinedFaceMesh_'+str(k) if type(k)==int else 'Geo_'+k)+'_0.npz')))
if __name__=='__main__':
 for k in [0,1,2,3,4,5,6,8,'Hair','HairProp']:
  d=data(k);v=d['v'];t=d['t'];print(k,d['image'])
  for i,u in enumerate(islands(v,t)[:24]):
   a=v[t[u].ravel()];print(i,len(u),np.round(100*a.min(0),1),np.round(100*a.max(0),1))
 print([i for i in rig if 'Arm' in i or 'Thigh' in i]);print({i:r[:3,3] for i,r in rig.items() if 'NPC L ' in i and ('Arm' in i or 'Hand' in i or 'Clav' in i)})
loadraw=data
def data(k):
 d=loadraw(k);d['v'][:,:2]*=-1;d['n'][:,:2]*=-1;return d
