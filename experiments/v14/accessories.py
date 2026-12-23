# Audit every extra body material against actual emitted triangles and UVs.
for extra in sorted(d.glob('Geo_Body_*.npz')):
 if extra.stem=='Geo_Body_0':continue
 with np.load(extra) as layer:
  lu=layer['uv'];lt=layer['t'];idx=int(layer['image'])
 for wt in (0,1):
  found=[];count=0
  for part in ('Outfit','Shoes'):
   path=M/'clothes'/f'Revue{part}_{wt}.nif'
   for sh in source(path)[1]['shapes']:
    name=sh['name']
    if 'Outline' in name:continue
    txpath=B/sh['textures'][0]
    ref_img=next((d/'textures').glob(str(idx)+'.*'))
    if np.mean(abs(readtex(txpath,'RGBA')-readtex(ref_img,'RGBA')))>9:continue
    pv,pt,pu,*_=known(path,name)
    found.append(pu);count+=len(pt)
  missing=int((cKDTree(np.vstack(found)).query(lu)[0]>.0006).sum()) if found else len(lu)
  print(extra.stem,'weight',wt,'UV missing',missing,'of',len(lu),'faces',count,'expected',len(lt))
  check(missing==0 and count>=len(lt),f'{extra.stem} material or mesh missing, preserve detached layers and alpha')
