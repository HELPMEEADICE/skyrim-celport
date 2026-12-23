# Orthographic rays in bind coordinates. Sample triangle interiors, not just vertices.
def depths(v,t,side):
 z,x=np.mgrid[115:108:-.1,-3:3.01:.1]
 out=np.full(z.shape,-np.inf)
 tris=v[t]
 for a,b,c in tris[(tris[:,:,2].max(1)>108)&(tris[:,:,2].min(1)<115)&(tris[:,:,0].min(1)<3)&(tris[:,:,0].max(1)>-3)]:
  b=b-a;c=c-a;det=b[0]*c[2]-b[2]*c[0]
  if abs(det)<1e-8:continue
  i=( (x-a[0])*c[2]-(z-a[2])*c[0])/det
  k=(-(x-a[0])*b[2]+(z-a[2])*b[0])/det
  np.maximum(out,side*(a[1]+b[1]*i+c[1]*k),out=out,where=(i>=0)&(k>=0)&(i+k<=1))
 return out
def collar():
 from scipy.spatial.transform import Rotation
 h,t,_,rows,_=known(M/'head/Head.nif')
 morph=tri_data(M/'head/Head.tri')[3]['SkinnyMorph']
 for wt in [0,1]:
  f=M/'clothes'/f'RevueOutfit_{wt}.nif'
  v,u,*_=known(f,'BaseSkin');j,r,*_=known(f,'RevueJacket')
  for side in [1,-1]:
   cloth=depths(j,r,side);skin=depths(v,u,side)
   for yaw,pitch in [(0,0),(45,0),(-45,0),(0,20),(0,-20)]:
    p=h+(1-wt)*morph
    pivot=rig[HEAD][:3,3]
    q=p+np.array([row.get(HEAD,0) for row in rows])[:,None]*(Rotation.from_euler('zx',[yaw,pitch],degrees=True).apply(p-pivot)+pivot-p)
    body=np.maximum(skin,depths(q,t,side))
    visible=cloth>body
    edge=np.where(visible.any(0),visible.argmax(0),70)
    # A one-pixel glimpse of a lapel does not close an open neckline.
    from scipy.ndimage import binary_opening
    start=binary_opening(visible,structure=np.ones((3,2),bool))
    leaks=(np.maximum.accumulate(start,axis=0)&(body>cloth)).sum()
    print('collar rays',wt,side,yaw,pitch,*np.percentile(edge,[5,50,95]),leaks)
    check(leaks==0,f'collar skin reappears at {leaks} samples weight={wt} side={side} yaw={yaw} pitch={pitch}')
    # Preserve a low neckline. Compare to VRM edge rather than fixed uniform dimensions.
collar()
def visual():
 im=np.array(Image.open(HERE/'close.png').convert('RGB'),dtype=int)
 assert im.shape==(600,1320,3)
 for i in range(4):
  a,b=[im[k:k+300,i*330:(i+1)*330][120:290,65:265] for k in (0,300)]
  # Derive cloth mask from all colours except background and skin.
  def cloth(rgb):
   r,g,b=rgb.transpose(2,0,1)
   skin=(r>215)&(g>150)&(r>b+13)&(r>=g)&(g>=b)
   return ~skin&(rgb!=193).any(2)
  x,y=cloth(a),cloth(b)
  if x.sum()<500:
   check(y.sum()<max(1800,3*x.sum()),'unexpected material at open neckline')
   continue
  overlap=(x&y).sum()/(x|y).sum()
  delta=(np.mean(np.where(x)[0])-np.mean(np.where(y)[0]))/24 if y.any() else 99
  ratio=y.sum()/x.sum()
  print('neckline',i,'IoU',round(overlap,3),'area',round(ratio,3),'delta z',round(delta,3),'positive high; +Y front, -Y back')
  check(overlap>.45 and .55<ratio<1.75 and abs(delta)<1.2,f'neckline mismatch view {i}')
visual()
