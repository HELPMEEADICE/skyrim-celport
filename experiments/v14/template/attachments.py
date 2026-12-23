"""Wrap a neck-only annulus on the pose envelope; move nearby clasps as rigid objects."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d

def attachments(v,original,ix,parts,tri,bones,axis,head,morph,bodies,pivot,headbone):
 h,t,_,rows,_=head
 bottom=h[-26:].mean(0)
 radius=np.ptp(h[-26:,0])/2
 groups=[];bands=[]
 for r in parts:
  ids=np.unique(tri[r]);ii=np.searchsorted(ix,ids)
  if np.any(ii>=len(ix)) or not np.array_equal(ix[ii],ids):continue
  q=original[ii]
  if np.max(abs(q[:,0]))>radius*1.7 or np.min(q[:,2])<bottom[2]-radius*.65:continue
  if np.mean(bones[ids]=='Neck')<.8:continue
  groups.append(ii)
  angles=np.arctan2(q[:,1]-axis[1],q[:,0]-axis[0])
  coverage=2*np.pi-np.diff(np.r_[np.sort(angles),angles.min()+2*np.pi]).max()
  if coverage>np.pi*1.65 and np.ptp(q[:,2])<np.ptp(q[:,0])*.7:bands.append(ii)
 if not bands:return []
 ids=np.concatenate(bands)
 center=(original[ids,:2].max(0)+original[ids,:2].min(0))/2
 rad=original[ids,:2]-center
 angles=np.arctan2(rad[:,1],rad[:,0]);norm=np.linalg.norm(rad,axis=1)
 unit=rad/np.maximum(norm[:,None],1e-8)
 target=(bottom[:2]+h[-790:-761,:2].mean(0))/2
 # Local section radius at each actual ring vertex in both body variants.
 faces=t[t.min(1)>=len(h)-790]
 weight=np.array([row.get(headbone,0) for row in rows])[:,None]
 geometry=[]
 for b,(skin,bt,*_) in enumerate(bodies):
  geometry.append(skin[bt])
  p=h+(1-b)*morph
  for yaw,pitch in ((0,0),(-45,0),(45,0),(0,-20),(0,20)):
   q=p+weight*(Rotation.from_euler('zx',[yaw,pitch],degrees=True).apply(p-pivot)+pivot-p)
   geometry.append(q[faces])
 alltri=np.vstack(geometry)
 alltri=alltri[np.max(abs(alltri[:,:,0]),axis=1)<radius*2.5]
 # Seat the bottom rim against the supporting neckline, retaining the original front overlap.
 z=v[ids,2].copy()
 z+=np.ptp(z)*(.28*unit[:,0]**10-.14*np.clip(unit[:,1]*2,0,1))
 v[ids,2]=z
 def ray(d,level):
  f=alltri[(alltri[:,:,2].min(1)<=level)&(alltri[:,:,2].max(1)>=level)]
  a,b,c=f.transpose(1,0,2);b=b-a;c=c-a
  r=np.r_[d,0];p=np.cross(r,c);det=(b*p).sum(1)
  inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10)
  s=np.r_[target,level]-a;u=(s*p).sum(1)*inv;w=np.cross(s,b);k=(w@r)*inv
  return np.max((w*c).sum(1)[(u>=0)&(k>=0)&(u+k<=1)]*inv[(u>=0)&(k>=0)&(u+k<=1)],initial=0.)
 def ring(level):
  grid=np.linspace(-np.pi,np.pi,64,endpoint=False)
  rr=np.array([ray([np.cos(a),np.sin(a)],level) for a in grid])
  return np.interp(angles,grid,np.maximum(rr,gaussian_filter1d(rr,1,mode='wrap')),period=2*np.pi)
 samples=np.linspace(z.min(),z.max(),6)
 rr=np.array([ring(level) for level in samples])
 req=np.array([np.interp(a,samples,r) for a,r in zip(z,rr.T)])
 if np.min(req)<radius*.25:return []
 old=v[ids].copy()
 # Retain the band thickness and smooth adjacent corrections without shrinking through skin.
 from scipy.spatial.distance import cdist
 distance=cdist(original[ids],original[ids])
 delta=req+radius*.05-norm
 correction=np.max(delta[None,:]-.75*distance,axis=1)
 v[ids,:2]=target+unit*(norm+correction)[:,None]
 print('neck ring',len(ids),'width',np.ptp(old[:,0]),np.ptp(v[ids,0]),'surface clearance',np.percentile(norm+correction-req,[0,50,95]))
 # Preserve local dimensions, account for rotation of the base normal.
 tree=cKDTree(original[ids]);rigid=[]
 for ii in groups:
  if any(ii is b for b in bands) or np.linalg.norm(np.ptp(original[ii],0))>radius*.85:continue
  dist,near=tree.query(original[ii])
  if dist.min()>radius*.22:continue
  ctr=original[ii].mean(0);_,nb=tree.query(ctr,k=min(10,len(ids)))
  local=original[ids[nb]];fit=v[ids[nb]]
  U,_,V=np.linalg.svd((local-local.mean(0)).T@(fit-fit.mean(0)))
  rot=U@np.diag([1.,1.,np.sign(np.linalg.det(U@V))])@V
  v[ii]=(original[ii]-local.mean(0))@rot+fit.mean(0)
  # Seat the clasp on the outer face; preserve its original anchor depth.
  # If the piece fills a cutout, the sewn rim must share the same rigid map.
  gaps=cKDTree(original[ii]).query(original[ids])[0]
  size=np.linalg.norm(np.ptp(original[ii],axis=0))
  pinned=np.flatnonzero(gaps<size*.095)
  if len(pinned)>=3:
   pin=ids[pinned]
   # Use the source orientation for a front-facing cutout; avoid skewing its border.
   tangent=ctr[:2]-center;tangent/=np.linalg.norm(tangent)+1e-10
   anchor=original[pin].mean(0)
   move=v[pin].mean(0)-anchor
   move[:2]+=tangent*max(0,np.max(req[pinned]+.04*radius-np.linalg.norm(original[pin,:2]+move[:2]-target,axis=1)))
   v[ii]=original[ii]+move
   blend=np.clip((size*.50-gaps)/(size*.40),0.,1.)[:,None]
   v[ids]+=(original[ids]+move-v[ids])*blend
  else:
   n=ctr[:2]-center;n/=np.linalg.norm(n)+1e-9
   shift=np.max(v[ids[nb],:2]@n)-np.min(v[ii,:2]@n)
   v[ii,:2]+=n*shift
  print('rigid clasp',len(ii),'width',np.ptp(original[ii,0]),np.ptp(v[ii,0]))
  rigid.append(ii)
 return rigid
