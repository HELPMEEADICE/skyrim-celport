from probe import *
p,t,u,rows,n=known(M/'head/Head.nif')
ds=tri_data(M/'head/Head.tri')[3]
for i in (0,1):
 q=(p+ds['SkinnyMorph']*(1-i))[-26:]
 for path in [M/'body'/f'femalebody_{i}.nif',M/'clothes'/f'RevueOutfit_{i}.nif']:
  v=known(path)[0];d,j=cKDTree(v).query(q)
  print(path.name,len(set(j)),d.max(),d.mean())
  assert len(set(j))==26 and d.max()<.001
