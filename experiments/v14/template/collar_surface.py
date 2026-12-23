import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

def fit_collar(v,head,morph,bodies,pivot,headbone,smooth):
 h,t,_,w,_=head
 # Generated neck loft, excluding the face and jaw
 n=len(h)-790
 t=t[t.min(1)>=n]
 seam=h[-26:].mean(0)
 width=np.ptp(h[-26:,0])/2
 axis=np.array([seam[0],(seam[1]+h[n:n+29,1].mean())/2])
 delta=v[:,:2]-axis
 dist=np.linalg.norm(delta,axis=1)
 angles=np.arctan2(delta[:,1],delta[:,0])
 region=(dist<width*1.13)&(v[:,2]>seam[2]-width)
 grid=np.linspace(-np.pi,np.pi,48,endpoint=False)
 diff=np.abs(np.angle(np.exp(1j*(angles[region,None]-grid))))
 pts=v[region]
 if not len(pts):return
 if len(pts)<6 or np.median(np.min(diff,axis=0))>.22:
  print("open neckline: preserve source contour");return
 rim=pts[np.argmax(pts[:,2,None]-width*np.maximum(diff-.10,0)*4,axis=0)]

 # Align opening to base of neck using the source front rim
 front=grid[np.sin(grid)>.95]
 lift=np.clip(seam[2]-width*.09-np.min(rim[np.sin(grid)>.95,2]),-width*.45,width*.45)
 lift=np.clip(lift,-.075*width,.075*width)
 fade=smooth(v[:,2],seam[2]-width*2.5,seam[2]-.2*width)*smooth(abs(delta[:,0]),width*2.8,width*1.18)
 v[:,2]+=lift*fade
 envelope=[]
 for wt,(body,bt,*_) in enumerate(bodies):
  p=h+(1-wt)*morph
  envelope.append(body[bt])
  for yaw,pitch in [(0,0),(45,0),(-45,0),(0,20),(0,-20)]:
   q=p+np.array([r.get(headbone,0) for r in w])[:,None]*(Rotation.from_euler('zx',[yaw,pitch],degrees=True).apply(p-pivot)+pivot-p)
   envelope.append(q[t])
 tris=np.vstack(envelope)
 tris=tris[(tris[:,:,2].max(1)>seam[2]-width)&(np.abs(tris[:,:,0]).min(1)<width*1.6)]
 a,b,c=tris.transpose(1,0,2);b=b-a;c=c-a
 def ray(d,z):
  cross=np.cross(d,c);det=(cross*b).sum(1)
  inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-9)
  s=np.r_[axis,z]-a;u=(s*cross).sum(1)*inv
  r=np.cross(s,b);k=(r@d)*inv
  return np.max(((r*c).sum(1)*inv)[(u>=0)&(k>=0)&(u+k<=1)],initial=0)
 target=[]
 for angle,x in zip(grid,rim):
  d=np.array([np.cos(angle),np.sin(angle),0])
  target.append(max(ray(d,x[2]+lift-dz*width*(.28+.72*np.sin(angle)**2)) for dz in [0,.14,.28]))
 radius=np.linalg.norm(rim[:,:2]-axis,axis=1)
 expansion=gaussian_filter1d(np.clip(target+width*.16-radius,0,width*.65),1.6,mode='wrap')
 print('collar surface',axis,seam[2],width,lift,'expansion',expansion[::4])
 push=np.interp(angles,grid,expansion,period=2*np.pi)
 v[:,:2]+=delta*(push/np.maximum(dist,width*.5)*fade*smooth(dist,width*2.4,width))[:,None]



 # Support front panels below open necklines with the chest surface.
 for body,bt,*_ in bodies:
  under=body[(body[:,1]>0)&(np.abs(body[:,0])<width*1.6)&(body[:,2]>seam[2]-width*2)]
  if not len(under):continue
  from scipy.spatial import cKDTree
  idx=np.flatnonzero((v[:,1]>0)&(abs(v[:,0])<width*1.55)&(v[:,2]>seam[2]-width*2))
  gap,near=cKDTree(under[:,[0,2]]).query(v[idx][:,[0,2]],k=min(4,len(under)))
  need=np.max(under[near,1]-.35*gap,axis=1)+.28-v[idx,1]
  v[idx,1]+=np.clip(need,0,width*.36)*smooth(abs(v[idx,0]),width*1.55,width)*smooth(v[idx,2],seam[2]-2*width,seam[2]-width)
