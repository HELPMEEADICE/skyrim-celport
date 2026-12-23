# BUILD
from automap import *
src=(W/'Hasunosora_Mod/src/outfit/make.py').read_text('utf8')
exec(src[src.index('def cut'):src.index('def jacket')]+src[src.index('def plane'):src.index('def shoes')])
dst=M/'clothes';im=Image.open(next((D/'textures').glob(str(int(data('Body')['image']))+'.*'))).convert('RGB')
dds(im,T/'clothes/School.dds')
d=data('Body');p=d['v']*factor;t=d['t'];u=d['uv']
a=islands(np.arange(len(p))[:,None].astype(float),t)
mapped=json.loads((HERE/'Geo_Body_0.weights.json').read_text())
def classify(r):
 q=p[t[r].ravel()];lo,hi=q[:,2].min(),q[:,2].max()
 ids=np.unique(t[r])
 if abs(q[:,0]).min()>arms[1,0]:
  fingers={b.split('Finger')[1][0] for i in ids for b in mapped[i] if 'Finger' in b}
  if (len(fingers)>=3 and any("Finger" in b and "2 [" in b for i in ids for b in mapped[i])) or (len(ids)<40 and any('Finger' in b and '2 [' in b for i in ids for b in mapped[i])):return 'hand'
 # Relative to leg chain, not a fixed garment height.
 ankle,knee,hip,waist=[xyz[b][2]*factor for b in ('rightFoot','rightLowerLeg','rightUpperLeg','hips')]
 def influence(parts):
  return np.mean([sum(w for b,w in mapped[i].items() if any(k in b for k in parts)) for i in ids])
 if hi<hip and (lo<ankle*.4 or influence(('Foot','Toe'))>.65):return 'shoe'
 if lo<hip and influence(('Calf','Foot','Toe'))>.12:return 'leg'
 if hi<waist+.35*(waist-knee) and lo<waist+.15*(waist-knee):return 'skirt'
 return 'top'
from garment_parts import segment
groups=segment(p,t,a,mapped,classify,HERE)
print('islands',{k:len(g) for k,g in groups.items()})
fab=refmat(kr.mesh/'clothes/UniformHairAcc.nif')
ink=refmat(kr.mesh/'clothes/UniformHairAcc.nif','UniformHairpin_Outline')
for r,col in [(fab,'clothes/School.dds'),(ink,'head/HairInk.dds')]:r['textures']=[tx(x) if x else '' for x in [col,'head/Flat_n.dds','head/Fabric_sk.dds','','','','','head/Polish_s.dds','']]
def bone(x,k):
 s='L' if x<0 else 'R'
 return next(i for i in rig if i.startswith(f'NPC {s} {k} ['))
def blendrow(b,c,x):return {b:1-x,c:x}
anchors={}
def streamers(ix,v,w):
 # Connected secondary chains hanging beyond the elbow must transform as
 # a unit. Their free ends can fall well below the T-pose arm height.
 from scipy.spatial.transform import Rotation
 out={}
 for r in groups['top']:
  ids=np.unique(t[r]);src=p[ids]
  if np.min(abs(src[:,0]))<=arms[1,0] or np.ptp(src[:,2])<np.linalg.norm(arms[2]-arms[1])*.45:continue
  slots=np.searchsorted(ix,ids)
  if np.any(slots>=len(ix)) or not np.array_equal(ix[slots],ids):continue
  # Require attachment bones rather than body or fingers.
  chain=set(int(k) for k in d['nodes'][d['joints'][ids,0]])
  if chain.intersection(human):continue
  side=np.sign(src[0,0])
  E,C=[rig[bone(side,k)][:3,3].copy() for k in ('Forearm','Hand')]
  C+=np.array([-.5*side,1.075,1.45]);E+=np.array([-.8*side,.75,1.15])
  unit=lambda a:a/np.linalg.norm(a)
  ray=unit((arms[2]-arms[1])*[side,1,1]);dst=unit(C-E)
  axis=np.cross(ray,dst)
  rot=Rotation.from_rotvec(unit(axis)*np.arccos(np.clip(ray@dst,-1,1)))
  # Keep free-end length, match wrist landmark, and bind to its rigid parent.
  v[slots]=C+rot.apply((src-arms[2]*[side,1,1])*86.77)
  for slot in slots:out[slot]={bone(side,'Forearm'):1.}
 print('distal accessory vertices',len(out))
 return out
def piece(name,mask,func,slot=32):
 ix,f=np.unique(t[mask],return_inverse=True)
 v,w=func(*p[ix].T)
 changed=0
 for j,srcid in enumerate(ix):
  prior=w[j];mix=.35 if name=='Jacket' else .5
  row={b:(1-mix)*x for b,x in prior.items()}
  for b,x in mapped[srcid].items():
   if name=='Jacket' and (' Hand ' in b or ' Finger' in b):b=bone(p[srcid,0],'Forearm')
   if name=='Loafers':b=bone(p[srcid,0],'Foot')
   row[b]=row.get(b,0)+mix*x
  if name in ('Loafers','Legwear'):row=mapped[srcid]
  w[j]=norm(row)
  changed+=int(any(abs(prior.get(b,0)-x)>1e-5 for b,x in w[j].items()))
 print(name,'VRM blend changed',changed,'/',len(ix))
 if name=='Jacket':
  from attachments import attachments
  clusters=attachments(v,p[ix]*86.77,ix,groups['top'],t,d['bones'][d['joints'][:,0]],xyz['neck']*scale_body,known(M/'head/Head.nif'),tri_data(M/'head/Head.tri')[3]['SkinnyMorph'],[known(M/'body'/f'femalebody_{wt}.nif','BaseSkin') for wt in (0,1)],rig[HEAD][:3,3],HEAD)
  rigid=streamers(ix,v,w)
  for cluster in clusters:
   anchor=max(cluster,key=lambda j:max(w[j].values()))
   for j in cluster:rigid[j]=dict(w[anchor])
  for slotid,row in rigid.items():w[slotid]=row
  w=relax(v,f.reshape(-1,3),w)
  for slotid,row in rigid.items():w[slotid]=row
 anchors[name]=(ix,v,w)
 c=shape('Revue'+name,v,f.reshape(-1,3),u[ix],w,slot,fab,double=True)
 c['v']=c['v']-np.array([0,0,0.6]) if 0 else c['v']
 return [c,shell(c,ink,.018*smooth(v[:,2],.03,.4))]
# Continuous deformation shared by the leg, patterned stockings and shoe attachments.
def lower(x,y,z):
 pts=np.c_[x,y,z]*86.77
 for side,sidekey in [(1,'right'),(-1,'left')]:
  idx=x*side>0
  src=np.array([xyz[sidekey+k]*scale_body for k in ('Foot','LowerLeg','UpperLeg')])
  target=np.array([rig[bone(side,b)][:3,3] for b in ('Foot','Calf','Thigh')])
  for axis in (0,1):
   shift=target[:,axis]-src[:,axis]
   shift[-1]=[0,-1.75][axis]
   pts[idx,axis]+=np.interp(pts[idx,2],src[:,2],shift)
 return pts,[{bone(d,'Foot'):1} for d in x]
shoeitems=piece('Loafers',np.concatenate(groups['shoe']),lower,37)
legparts=groups['leg']+groups['sock']
legitems=piece('Legwear',np.concatenate(legparts),lower) if legparts else []
shoe_variants=[shoeitems,shoeitems]
pel='NPC Pelvis [Pelv]';sp='NPC Spine [Spn0]';mid='NPC Spine1 [Spn1]'
def sleeve(x,y,z,v):
 from scipy.spatial.transform import Rotation

 a=np.abs(x)
 sign=np.sign(x)
 # Rest coordinates are mirrored into one sagittal half, then mirrored back.
 A,E,C=[rig[bone(1,k)][:3,3].copy() for k in ('UpperArm','Forearm','Hand')]
 C+=np.array([-.5,1.075,1.45])
 E+=np.array([-.8,.75,1.15])
 X=np.array([1.,0.,0.])
 def frame(direction):
  d=direction/np.linalg.norm(direction)
  axis=np.cross(X,d);return Rotation.from_rotvec(axis/np.linalg.norm(axis)*np.arccos(d[0]))
 r1,r2=frame(E-A),frame(C-E)
 anchor,elbow,end=arms[:,0]
 anchor+=(elbow-anchor)*.065
 y0=np.interp(a,arms[:,0],arms[:,1])
 z0=np.interp(a,arms[:,0],arms[:,2])-(end-elbow)*np.interp(a,arms[:,0],[.065,.045,.018])
 radial=1.0*np.c_[0*a,(y-y0)*89,(z-z0)*87]*(1+0.065*smooth(a,.44,.51))[:,None]
 along=(a-anchor)/(elbow-anchor)
 low=(a-elbow)/(end-elbow)
 upper=A+along[:,None]*(E-A)+r1.apply(radial)
 lower=E+low[:,None]*(C-E)+r2.apply(radial)
 bend=smooth(a,elbow-.053,elbow+.053)
 b=upper+(lower-upper)*bend[:,None]
 b[:,0]*=sign
 # Blend the shoulder cap in the rest pose. Keep underarm clear of torso.
 blend=smooth(a+.29*(z-1.23),.08,0.17)*smooth(z,1.11,1.18)
 v+=blend[:,None]*(b-v)
 return v
def armrows(v,x,y,z,rows):
 # Compute weights in bind space so coincident island boundaries move together.
 for j,(p,xi,zi) in enumerate(zip(v,x,z)):
  if abs(xi)<.055 or zi<1.055:continue
  side=np.sign(xi)
  A,E,C=[rig[bone(side,k)][:3,3] for k in ('UpperArm','Forearm','Hand')]
  axis=(E-A)/np.linalg.norm(E-A)
  t=np.dot(p-A,axis)
  lateral=abs(p[0])
  w=smooth(lateral,4,14)*smooth(p[2]+1.6*lateral,111,127)
  arm=smooth(lateral+.18*t,8.7,17.8)
  fore=smooth(t,np.linalg.norm(E-A)-6.5,np.linalg.norm(E-A)+6)
  if lateral>14 and p[2]<98:w=max(w,smooth(lateral,12,18))
  alpha=smooth(abs(xi),.154,.233)
  w+=(1-w)*alpha;arm+=(1-arm)*alpha
  vals={SPINE:1-w,bone(side,'Clavicle'):w*(1-arm),bone(side,'UpperArm'):w*arm*(1-fore),bone(side,'Forearm'):w*arm*fore}
  rows[j]={k:float(r) for k,r in vals.items() if r>1e-6}
 # Smooth weights in continuous bind space including split UVs, per side.
 for side in [-1,1]:
  group=np.flatnonzero((side*x>.045)&(z>1.04))
  bones=[SPINE]+[bone(side,k) for k in ('Clavicle','UpperArm','Forearm')]
  mat=np.array([[rows[j].get(k,0.) for k in bones] for j in group])
  from scipy.spatial import cKDTree
  from scipy.sparse import coo_matrix
  tree=cKDTree(v[group])
  dist=tree.sparse_distance_matrix(tree,6,output_type='coo_matrix')
  dist.data=np.exp(-.5*(dist.data/2.25)**2)
  W=dist.tocsr()
  area=1/np.asarray(W.sum(axis=1)).ravel()
  weighted=W.multiply(area[None,:])
  for _ in range(3):
   mat=(weighted@mat)/np.asarray(weighted.sum(axis=1))
  for j,r in zip(group,mat):
   a=smooth(abs(x[j]),.055,.089)*smooth(z[j],1.055,1.13)
   if a<=0:continue
   r=r*a;r[0]+=1-a
   r[r<.001]=0;r/=r.sum()
   rows[j]={k:float(f) for k,f in zip(bones,r) if f>0}
 return rows



def relax(v,faces,rows):
 from scipy.spatial.transform import Rotation
 from scipy.sparse import csr_matrix
 from scipy.optimize import minimize
 for side in (-1,1):
  bones=[SPINE]+[bone(side,k) for k in ('Clavicle','UpperArm','Forearm')]
  ids=np.array([j for j,r in enumerate(rows) if side*v[j,0]>4 and v[j,2]>72 and set(r)<=set(bones)])
  _,ix,rev=np.unique(v[ids].round(4),axis=0,return_index=True,return_inverse=True)
  rev=rev.ravel();P=v[ids[ix]];N=len(P)
  w0=np.array([[rows[j].get(k,0.) for k in bones] for j in ids[ix]])
  lookup=np.full(len(v),-1);lookup[ids]=rev
  edges=lookup[np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[0,2]]])]
  edges=np.unique(np.sort(edges[edges.min(1)>=0],axis=1),axis=0)
  lengths=np.linalg.norm(P[edges[:,0]]-P[edges[:,1]],axis=1)
  edges=edges[lengths>.035];L=lengths[lengths>.035]
  incidence=csr_matrix((np.tile([1.,-1.],len(L)),(np.repeat(np.arange(len(L)),2),edges.flatten())),shape=(len(L),N))
  poses=[]
  for angles in [(8,50,0),(4,0,88),(12,62,60),(-3,-16,30)]:
   a=[P]
   for j in range(1,4):
    q=P.copy()
    for k in range(j,0,-1):
     rot=Rotation.from_euler('x' if k==3 else 'y',angles[k-1]*(1 if k==3 else -side),degrees=True).as_matrix()
     pivot=rig[bones[k]][:3,3]
     q=(q-pivot)@rot.T+pivot
    a.append(q)
   poses.append(np.stack(a,1)-P[:,None,:])
  def energy(flat):
   h=flat.reshape(-1,4);den=h.sum(1,keepdims=True)+1e-12;w=h/den
   loss=3.5*((w-w0)**2).sum();g=7.0*(w-w0)
   for tr in poses:
    q=P+np.einsum('ni,nij->nj',w,tr)
    vec=incidence@q
    length=np.maximum(np.linalg.norm(vec,axis=1),1e-9)
    diff=length-np.clip(length,.84*L,1.15*L)
    wt=1/np.maximum(.28,L)
    loss+=np.dot(diff*diff,wt)
    grad=incidence.T@(vec*(2*diff*wt/length)[:,None])
    g+=np.einsum('nj,nij->ni',grad,tr)
   return loss,((g-(w*g).sum(1,keepdims=True))/den).ravel()
  bounds=[(max(0.,f-.18),min(1.,f+.18)) if .0001<f<.9999 else (f,f) for f in w0.ravel()]
  sol=minimize(energy,w0.ravel(),jac=True,method='L-BFGS-B',bounds=bounds,options={'maxiter':90})
  w=sol.x.reshape(-1,4);w[w<.0006]=0;w/=w.sum(1,keepdims=True)
  for j,r in zip(ids,w[rev]):rows[j]={k:float(f) for k,f in zip(bones,r) if f>0}
 return rows

def jacket(x,y,z):
 xx=abs(x);s=np.sign(x);arm=smooth(xx,.095,.215)*smooth(z,1.09,1.17)
 v=np.c_[x*86.77,y*86.77-1.75,z*86.77+0]
 v=sleeve(x,y,z,v)
 from shoulder_fit import fit
 v=fit(v,np.c_[x,y,z],arms.copy(),rig[bone(1,'UpperArm')][:3,3].copy(),rig[bone(1,'Forearm')][:3,3].copy(),smooth)
 from collar_surface import fit_collar
 fit_collar(v,known(M/'head/Head.nif'),tri_data(M/'head/Head.tri')[3]['SkinnyMorph'],[known(M/'body'/f'femalebody_{wt}.nif','BaseSkin') for wt in (0,1)],rig[HEAD][:3,3],HEAD,smooth)
 rows=[]
 for xi,zi,m,k in zip(x,z,arm,xx):
  if zi<.80:
   rows.append({bone(xi,'Thigh'):1});continue
  if zi<.94:w=blendrow(pel,sp,smooth(zi,.84,.94))
  elif zi<1.045:w=blendrow(sp,mid,smooth(zi,.94,1.045))
  else:w=blendrow(mid,SPINE,smooth(zi,1.045,1.15))
  if m:
   w={b:r*(1-m) for b,r in w.items()}
   for b,r in blendrow(bone(xi,'UpperArm'),bone(xi,'Forearm'),smooth(k,.28,.36)).items():w[b]=r*m
  rows.append(w)
 return v,armrows(v,x,y,z,rows)
def skirt(x,y,z):
 v=np.c_[x*86.77,y*86.77-1.75,z*86.77+0-0*smooth(z,.88,.74)]
 rows=[]
 for xi,yi,zi in zip(x,y,z):
  k=(.20+.36*smooth(yi,-.075,.053))*smooth(zi,.894,.727)*smooth(abs(xi),.012,.085)
  l=.5+.5*np.tanh(xi/.082)
  rows.append({pel:1-k,bone(-1,'Thigh'):k*(1-l),bone(1,'Thigh'):k*l})
 return v,rows
sk=np.concatenate(groups['skirt']) if groups['skirt'] else []
from neck_profile import duplicate
_island_keep=[]
atlas_rgb=np.asarray(im)
for r in groups['top']:
 ids=np.unique(t[r])
 # A neck-weighted jewel is not a second neck. Require a wrap-around skin patch.
 q=p[ids]; axis=xyz['neck']*factor
 angles=np.arctan2(q[:,1]-axis[1],q[:,0]-axis[0])
 wraps=len(np.unique(np.floor((angles+np.pi)*4/np.pi)))>=6
 tex=atlas_rgb[tuple(((u[ids,::-1]%1)*im.size[::-1]).astype(int).T)].astype(float)
 ref=np.median(tex,axis=0)
 skinlike=ref[0]>ref[1]>ref[2] and ref[2]>.65*ref[0] and ref[0]>180
 if wraps and skinlike and np.ptp(q[:,2])>arms[0,0]*.3 and duplicate(p[ids],[mapped[i].get(HEAD,0) for i in ids],arms[0,0],xyz['neck'][2]*factor):
  print('removed redundant neck',len(r));continue
 _island_keep.append(r)
rest=np.concatenate(_island_keep)
items=piece('Jacket',rest,jacket)+(piece('Skirt',sk,skirt) if len(sk) else [])+legitems
# Secondary material layers may contain detached trim, lace, and clasps.
from garment_layers import attach
extras,shoes=attach(D,p,anchors,factor,skirt,fab)
items.extend(extras)
for i,parts in enumerate(shoe_variants):
 emit(dst/f'RevueShoes_{i}.nif',parts+shoes)
for i in (0,1):
 f=M/'body'/f'femalebody_{i}.nif'
 v,tri,uv,w,n=known(f,'BaseSkin')
 # Retain standard neck, wrist, hand and legs
 if i==0:mask=v[tri,2].min(1)>70
 q,tt,uu,rows=cut(v,tri,uv,w,mask)
 c=shape('BaseSkin',q,tt,uu,rows,32,refmat(f))
 emit(dst/f'RevueOutfit_{i}.nif',[c,shell(c,refmat(f,'BaseSkin_Outline'),.012*smooth(q[:,2],12,14)*smooth(q[:,2],62,55)),*items])


 first=[]
 for h in [c,items[0],items[1]]:
  v=h['v'];t=h['t']
  # First-person keep: whole-island decision, never clip inside a component.
  ai=islands(np.arange(len(v))[:,None].astype(float),t)
  keepmask=np.zeros(len(t),bool)
  for r in ai:
   if (v[t[r],2].min()>72 and np.abs(v[t[r],0]).min()>15) or all(any('Forearm' in b for b in h['weights'][i]) for i in np.unique(t[r])):keepmask[r]=True
  q,tt,uu,rr=cut(v,t,h['uv'],h['weights'],keepmask)
  if len(q)==0:continue
  first.append(shape(h['name'],q,tt,uu,rr,32,{k:h[k] for k in ['mat','st','flags1','flags2','textures','alpha']}))
 emit(dst/f'1stpersonRevueOutfit_{i}.nif',first)
