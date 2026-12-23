from probe import *
def loadpart(name):
 f=M/name
 sh=source(f)[1]['shapes'][0];path=B/sh['textures'][0]
 v,t,uv,*_=known(f,sh['name'])
 im=np.asarray(Image.open(path).convert('RGB'))
 col=im[tuple(((uv[:,::-1]%1)*im.shape[:2]).astype(int).T)].astype(float)
 return v,uv,col,path
def med(c):
 return np.median(c[(c[:,0]>165)&(c[:,1]>100)&(c[:,2]<c[:,0])],axis=0)
def measure():
 v,u,c,path=loadpart('head/Head.nif')
 face=med(c[(v[:,2]>117)&(v[:,2]<125)&(v[:,1]>0)])
 stats={'seam':med(c[-26:]),'face':face,'neck':med(c[u[:,1]>.25])}
 errors={}
 for i in [0,1]:
  b,bu,bc,_=loadpart(f'body/femalebody_{i}.nif')
  stats['body']=med(bc)
  for k in ['hands','feet']:
   p,uv,x,_=loadpart(f'body/female{k}_{i}.nif')
   stats[k]=med(x)
   dist,ix=cKDTree(p).query(b);mask=dist<.001
   errors[k+str(i)]=round(float(abs(bc[mask]-x[ix[mask]]).max()),2)
  _,ix=cKDTree(b).query(v[-26:])
  errors['neck'+str(i)]=float(abs(bc[ix]-c[-26:]).max())
 print('RGB medians',{k:q.tolist() for k,q in stats.items()},'max seam RGB error',errors)
 return stats,errors
if __name__=='__main__':measure()
