from probe import *
gold=W/'PoppinParty_Mod/build/ToyamaKasumi'
base=gold/'Meshes/ToyamaKasumi/head'
tex=gold/'Textures/ToyamaKasumi/head'
X.mkdir(parents=True,exist_ok=True)
def image(k):return Image.open(D/f'textures/{k}.png').convert('RGBA')
scale=12.0/np.ptp(data(8)["v"][:,0]);shift=np.array([0,-1.75,113.464-scale*data(8)['v'][:,2].min()])
def ref(label):
 r=refmat(base/(label+'.nif'));r['textures']=[v.replace('ToyamaKasumi',ID) for v in r['textures']];return r
for f in tex.glob('*.dds'):
 if f.stem not in ['Polish_n','Hair','Hat','Face','Face_n','Eyes','FaceParts','HairInk','FaceInk','HatInk']:copy(f,F/f.name)
copy(gold/'Textures'/FGB/'FaceTint/ToyamaKasumi.esp/00000850.dds',FT)
hairID=int(data('Hair')['image'])
props=[]
for path in sorted(D.glob('Geo_HairProp_*.npz')):
 prop=dict(np.load(path))
 for field in ['v','n']:prop[field][:,:2]*=-1
 props.append(prop)
glowPart=next((q for q in props if int(q['image'])!=hairID),props[0])
accessory=next((q for q in props if int(q['image'])==hairID and q is not glowPart),None)
print('hair image',hairID,'detail',int(glowPart['image']),'separate accessory',accessory is not None)
for k,name in [(int(data(8)['image']),'FaceParts'),(int(data(6)['image']),'Eyes'),(hairID,'Hair'),(int(glowPart['image']),'Strands')]:
 im=image(k);dds(im if name=="Strands" else im.convert('RGB'),F/(name+'.dds'))
for k,color in [('HairInk',(85,38,45)),('FaceInk',(109,57,50))]:dds(Image.new('RGB',(64,64),color),F/(k+'.dds'))
src=(W/'Hasunosora_Mod/src/head/make.py').read_text('utf8')
exec(src[src.index('def atlas'):src.index('def expressions')].replace("image('Face_col0')","image(0)"))
def combine(items):
 vs=[];ts=[];us=[];offset=0
 for k,sel in items:
  d=data(k);v=d['v'];t=d['t'];isle=islands(v,t)
  if sel!=None:t=t[np.concatenate([isle[i] for i in sel])]
  ix,ti=np.unique(t,return_inverse=True);ts.append(ti.reshape(-1,3)+offset);vs.append(v[ix]);us.append(d['uv'][ix]);offset+=len(ix)
 return np.vstack(vs),np.vstack(ts),np.vstack(us)
def neck(v,t,u):
 p=v*scale+shift
 atlas(p,t,u)
 # weld UV duplicates and choose closed boundary nearest body
 from collections import Counter,defaultdict
 _,orig,idx=np.unique(v.round(5),axis=0,return_index=True,return_inverse=True)
 faces=idx.reshape(-1)[t]
 edges=Counter(tuple(sorted((i,j))) for f in faces for i,j in zip(f,np.roll(f,1)) if i!=j)
 graph=defaultdict(set)
 for (i,j),count in edges.items():
  if count==1:graph[i].add(j);graph[j].add(i)
 tree=cKDTree(data('Body')['v']);rings=[];seen=set()
 for node in graph:
  if node in seen:continue
  todo=[node];group=set()
  while todo:
   n=todo.pop()
   if n in group:continue
   group.add(n);todo.extend(graph[n]-group)
  seen.update(group)
  if len(group)<6 or any(len(graph[n])!=2 for n in group):continue
  ring=orig[sorted(group)];pts=v[ring]
  if pts[:,0].min()>=0 or pts[:,0].max()<=0:continue
  order=np.argsort(np.arctan2(*(pts[:,:2]-pts[:,:2].mean(0)).T[::-1]))
  circle=idx.reshape(-1)[ring[order]]
  if all(j in graph[i] for i,j in zip(circle,np.roll(circle,1))):rings.append((tree.query(pts)[0].mean(),ring))
 assert rings,'no valid neck opening'
 dist,r=min(rings,key=lambda x:x[0]);print('neck boundary',len(r),dist)
 print('ring',len(r))
 a,f,b,w,_=known(base/'Head.nif');off=len(a)-790;keep=f[(f>=off).all(1)]-off
 from neck_profile import loft
 neckbone=next(k for k in rig if k.startswith('NPC Neck ['))
 lower=a[-26:];upper=p[r];mid=lower+.5*tri_data(base/'Head.tri')[3]['SkinnyMorph'][-26:]
 def polar(q):
  xy=q[:,:2]-(q[:,:2].max(0)+q[:,:2].min(0))/2
  return np.arctan2(xy[:,1],xy[:,0])
 def sample(q,theta):
  return np.stack([np.interp(theta,polar(q),x,period=2*np.pi) for x in q.T],1)
 rings=[];rows=[];faces=[];uvs=[];cursor=0
 for j in range(27):
  count=[29]*16+[30]*10+[26]
  if j==27:break
  s0=.13+.70*j/25 if j<26 else 1.
  theta=(np.arange(count[j])+.5)*2*np.pi/count[j]
  pts,wh,wn=loft(sample(upper,theta),sample(mid,theta),s0)
  if j==26:pts=lower
  wh*=1-.55*smooth(s0,.35,.88)
  rings.append(pts)
  rows.extend(w[-26:] if j==26 else [{k:x for k,x in ((HEAD,wh),(neckbone,wn),(SPINE,1-wh-wn)) if x>1e-7}]*len(pts))
  uvs.append(b[-26:] if j==26 else np.c_[.59+.025*np.cos(theta),.5+.015*np.sin(theta)])
 coords=np.vstack(rings)
 def join(pts,ia,ib):
  def sort(ids):
   ang=polar(pts[ids])%(2*np.pi)
   return ids[np.argsort(ang)],np.sort(ang)
  aa,x=sort(ia);bb,y=sort(ib)
  # sweep synchronized circles starting at their last vertex before zero
  i=k=0;out=[]
  while i<len(x) or k<len(y):
   l=aa[i-1];m=bb[k-1]
   if k==len(y) or (i<len(x) and x[i]+(x[i-1] if i else x[-1]-2*np.pi)<y[k]+(y[k-1] if k else y[-1]-2*np.pi)):out.append([l,m,aa[i]]);i+=1
   else:out.append([l,m,bb[k]]);k+=1
  return np.array(out)
 for j in range(26):
  ids=np.arange(len(rings[j]))+cursor;cursor+=len(ids)
  faces.append(join(coords,ids,np.arange(len(rings[j+1]))+cursor))
 bridge=join(np.vstack([p,coords]),r,np.arange(29)+len(p))
 ids,tr=np.unique(bridge,return_inverse=True)
 q=np.vstack([p,coords])[ids]
 ub=np.c_[.59+.025*np.cos(polar(q)),.5+.015*np.sin(polar(q))]
 bw=[{HEAD:1.} if i<len(p) else rows[i-len(p)] for i in ids]
 return np.vstack([p,q,coords]),np.vstack([t,tr.reshape(-1,3)+len(p),np.vstack(faces)+len(p)+len(q)]),np.vstack([u,ub,*uvs]),[{HEAD:1.}]*len(p)+bw+rows
lip=np.median(combine([(8,[1])])[0][:,2])
eyeZ=np.median(data(6)['v'][:,2])
def keys(label,p):
 ds=tri_data(base/'Head.tri')[3];out={k:np.zeros_like(p) for k in ds}
 x,y,z=((p-shift)/scale).T
 mouth=np.exp(-(x/.019)**4-((z-lip)/.017)**2)*smooth(y,-.025,-.056)
 eye=smooth(abs(x),.01,.022)*smooth(abs(x),.078,.059)*smooth(abs(z-eyeZ),.043,.018)*smooth(y,-.026,-.049)
 iris=label in ('Eyes','EyeLight')
 for i,k in enumerate(out):
  a=out[k]
  if i<16 or k=='CombatShout':
   amp=[1,1.24,-.07,.27,.2,.4,.5,.12,.32,.44,.29,.84,.54,.37,.3,.16,1.15][i if i<16 else 16]
   a[:,2]=amp*mouth*np.where(z>=lip,.21,-.81)
   a[:,0]=x*scale*mouth*([.07,.11,.01,-.1,0,.25,.14,-.05,.19,.04,.02,-.23,-.38,-.09,.02,-.21,.15][i if i<16 else 16])
  elif k.startswith(('Blink','Squint')):
   side=x<0 if 'Left'in k else x>0
   w=side*(1 if k.startswith('Blink') else .4)
   a[:,2]=((eyeZ-.008)-z)*scale*eye*w*.94
   if iris or label=='Eyelids':a[:,1]=-w*2.5
   if iris:a[:,2]=w*scale*((eyeZ-.01)+(z-(eyeZ-.008))*.009-z)
   if label in ('EyeWhite','Lashes'):
    a[:,2]=w*scale*((eyeZ-.01)+.002*((abs(x)-.043)/.023)**2+(z-eyeZ)*.073-z)
    a[:,1]=w*(.69-.15*smooth(abs(x),.04,.06))
  elif k.startswith('Look') and iris:a[:]=dict(Down=[0,0,-.33],Up=[0,0,.33],Left=[-.35,0,0],Right=[.35,0,0])[k[4:]]
  elif k.startswith('Brow') and label=='Brows':a[:,2]=(x<0 if 'Left'in k else x>0)*(.32 if 'Up'in k else -.3 if 'Down'in k else -.17)
  elif k=='SkinnyMorph' and label=='Head':a[-26:]=ds[k][-26:]
  elif k.startswith(('Mood','Dialogue','Combat')):
   e=k.replace('Mood','').replace('Dialogue','').replace('Combat','')
   amp=dict(Anger=-.42,Fear=.42,Happy=.54,Sad=-.33,Surprise=.61,Puzzled=.18,Disgusted=-.24,Neutral=0)[e]*(.74 if 'Dialogue'in k else 1)
   a[:,2]=amp*(mouth*smooth(abs(x),.001,.014)+(.65 if label=='Brows' else .16*eye))
 if label=='Head':
  for key,vec in out.items():
   if key!='SkinnyMorph':
    vec[p[:,2]<117.2]=0
 return out
cuts={'Head':[(5,None),(2,[0]),(8,[0])],'Brows':[(0,None)],'NoseLine':[(8,[9])],'Mouth':[(8,[1])],'Teeth':[(8,[2,3,4,5])],'Lashes':[(3,[2,5,10,12,15,18,21,23])],'Eyelids':[(4,None)],'EyeWhite':[(3,[0,1])],'Eyes':[(6,None)],'EyeLight':[(3,[3,4,6,7])]}
pieces={}
for name,items in cuts.items():
 v,t,u=combine(items);p=v*scale+shift;rows=HEAD
 if name=='Head':
  u[:,1]*=.25;p,t,u,rows=neck(v,t,u)
 pieces[name]=shape(ID+name,p,t,u,rows,30,ref(name),keys=keys(name,p),paths={0:'head/'+('Face' if name=='Head' else 'Eyes' if name=='Eyes' else 'FaceParts')+'.dds'},double=name!='Head')
hair=data('Hair');v=hair['v'];t=hair['t'];ix=islands(np.arange(len(v))[:,None].astype(float),t)
mask=np.ones(len(t),bool);# Small detached upper hair clusters for wearable slot
clusters=[r for r in ix[1:] if len(r)<len(t)*.15 and v[t[r],2].mean()>eyeZ]
if accessory is None:mask[np.concatenate((clusters or ix[1:])[:2])]=False
front=v[t,1].mean(1)<-.04
for name,d,sel in [('HairBase',hair,mask&~front),('Hair',hair,mask&front),('HairGlow',glowPart,slice(None)),('RevueHairAcc',accessory if accessory is not None else hair,slice(None) if accessory is not None else ~mask)]:
 i,ti=np.unique(d['t'][sel],return_inverse=True);p=d['v'][i]*scale+shift;u=d['uv'][i];t=ti.reshape(-1,3)
 low=smooth(p[:,2],120,108);p[:,1]+=np.tanh(p[:,1]*.34)*2.2*low;p[:,2]+=low*(1.6+.6*smooth(p[:,1],-2,3))
 rows=[{HEAD:1-r,SPINE:r} for r in .84*low]
 p[:,2]+=4.0*smooth(p[:,1],-1,3)*smooth(p[:,2],118,108)
 acc=name.startswith('Revue');glow=name=='HairGlow'
 c=shape(name if acc else ID+name,p,t,u,rows,42 if acc else 31,ref('Hair' if acc else name),paths={0:'head/Strands.dds' if glow else 'head/Hair.dds'},alpha=(4844,80) if glow else None,double=True)
 if acc:emit(M/'clothes/RevueHairAcc.nif',[c,shell(c,ref('Hair_Outline'),.017)])
 else:pieces[name]=c
for name in ['Head','HairBase','Hair']:
 c=pieces[name];x,y,z=c['v'].T;width=.021
 if name=='Head':
  width=.03*smooth(abs(x),5.5,7.4)*smooth(z,114,117);width[-790:]=0
 pieces[name+'_Outline']=shell(c,ref(name+'_Outline'),width)
for name,c in pieces.items():emit(M/'head'/(name+'.nif'),[c])
emit(FG,list(pieces.values()),True)
