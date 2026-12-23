from skincheck import *
stats,errors=measure()
target=stats['face']
from palette_skin import adjust
for key,path in [('neck',F/'Face.dds')]+[(k,T/'body'/('female'+k+'_1.dds')) for k in ['body','hands','feet']]:
 im=np.asarray(Image.open(path).convert('RGBA')).copy()
 for i in range(0,len(im),128):
  if key=='neck' and (i<1024 or i>=3072):continue
  block=im[i:i+128,:,:3]
  rgb=block.astype(np.float32)
  result=adjust(rgb,key,stats,target)
  # Preserve local shadow gradients below the darkest regional midtone.
  low=np.min([stats[k] for k in ('hands','feet','body','neck')],axis=0)
  shadow=np.maximum(0,low-rgb)
  result=np.minimum(result,target-1-.84*shadow)
  block[:]=np.clip(np.rint(result),0,255)
 dds(Image.fromarray(im),path)
