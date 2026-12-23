from pathlib import Path
import json,struct,io
from PIL import Image
import numpy as np
S=Path(__file__).resolve().parent.parent
def extract(n):
 k=(S.parent/'actor.txt').read_text().strip();d=S/'extracted_vrm'/k;t=d/'textures';t.mkdir(exist_ok=True,parents=True)
 b=(S.parent/'source.vrm').read_bytes()
 magic,v,l,size,tag=struct.unpack_from('<4sIII4s',b);assert (magic,v,l,tag)==(b'glTF',2,len(b),b'JSON')
 j=json.loads(b[20:20+size]);buf=b[28+size:];assert b[24+size:28+size]==b'BIN\0'
 (d/'source.json').write_text(json.dumps(j,ensure_ascii=False,indent=1),'utf8')
 (d/'source.glb').write_bytes(b)
 def view(i):
  a=j['bufferViews'][i];o=a.get('byteOffset',0);return buf[o:o+a['byteLength']]
 def arr(i):
  a=j['accessors'][i];c=a['count'];m=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4)[a['type']]
  dt={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
  def read(z,typ,count):return np.frombuffer(view(z['bufferView']),typ,count,z.get('byteOffset',0))
  x=read(a,dt,c*m).reshape(c,m).copy() if 'bufferView'in a else np.zeros((c,m),dt)
  if 'sparse'in a:
   s=a['sparse'];i=s['indices'];x[read(i,{5121:'u1',5123:'<u2',5125:'<u4'}[i['componentType']],s['count'])]=read(s['values'],dt,s['count']*m).reshape(-1,m)
  return x
 for i,a in enumerate(j['images']):
  raw=view(a['bufferView']);im=Image.open(io.BytesIO(raw));im.load();(t/f'{i}.{im.format.lower()}').write_bytes(raw)
 for a in j['textures']:assert a['source']<len(j['images'])
 def xyz(x):return x[:,[0,2,1]]*[1,-1,1]
 print(k,j['extensions']['VRMC_vrm'].keys())
 for node in j['nodes']:
  if 'mesh'not in node:continue
  m=j['meshes'][node['mesh']]
  for i,p in enumerate(m['primitives']):
   a=p['attributes'];v=xyz(arr(a['POSITION']));names=m.get('extras',{}).get('targetNames',[])
   morph={key:xyz(arr(z['POSITION'])).astype('f') for key,z in zip(names,p.get('targets',[])) if 'POSITION'in z}
   out=dict(v=v,n=xyz(arr(a['NORMAL'])),uv=arr(a['TEXCOORD_0']),t=arr(p['indices']).reshape(-1,3).astype('i'),mat=p['material'],image=j['textures'][j['materials'][p['material']]['pbrMetallicRoughness']['baseColorTexture']['index']]['source'])
   if 'skin'in node:out.update(nodes=j['skins'][node['skin']]['joints'],bones=[j['nodes'][b]['name'] for b in j['skins'][node['skin']]['joints']],joints=arr(a['JOINTS_0']),weights=arr(a['WEIGHTS_0']))
   np.savez(d/(m['name']+'_'+str(i)+'.npz'),**out,**morph)
   if 'Geo'in m['name'] or not node['mesh']:print(m['name'],i,v.min(0).round(3),v.max(0).round(3),len(names),len(p.get('targets',[])),names[:4])
if __name__=='__main__':
 for n in ['source']:extract(n)
