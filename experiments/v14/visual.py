from pathlib import Path
from PIL import Image
import numpy as np,sys
def evaluate(path):
 im=np.array(Image.open(path).convert('RGB'),float)
 h,w=im.shape[0]//2,im.shape[1]//4
 assert h==740 and w==340
 errors=[]
 for view in [0,1]:
  src,dst=np.split(im[view*h:(view+1)*h,:w*2],2,axis=1)
  # Detect small skin patches where reference hosiery covers the entire leg.
  def exposed(img):
   roi=img[408:480,95:245]
   red,green,blue=roi.astype(float).transpose(2,0,1)
   return int(((red>185)&(red-blue>23)&(green>120)&(green<red)).sum())
  before,after=exposed(src),exposed(dst)
  if before<10 and after>25:errors.append(('skin',view,before,after))
  for y in range(420,660,20):
   def sample(a):
    cut=a[y:y+20,70:270]
    return cut[(cut!=193).any(2)]
   a,b=sample(src),sample(dst)
   if min(len(a),len(b))<100:continue
   diff=np.abs(np.median(a,0)-np.median(b,0)).mean()
   if diff>60:errors.append((view,y,round(float(diff),1)))
 return errors
if __name__=='__main__':
 for p in sys.argv[1:]:print(p,evaluate(Path(p)/'Gakumas_Mod/src/Actor/audit.png'))
