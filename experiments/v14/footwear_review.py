"""Independent per-foot render check. Align rows by foreground extent for T vs A stance."""
import numpy as np, json,sys
from pathlib import Path
from PIL import Image
def sample(a):
 out=[]
 for row in a:
  fg=row[(row!=193).any(axis=1)]
  if len(fg)<4: out.append(None)
  else:out.append(fg[np.linspace(0,len(fg)-1,48).astype(int)])
 return out
def inspect(path):
 im=np.asarray(Image.open(path).convert('RGB'),float)
 assert im.shape==(720,1080,3)
 results={}
 for name,left,right in [('frontA',0,270),('frontB',270,540),('side',540,1080)]:
  a,b=[sample(i[:,left:right]) for i in np.split(im,2)]
  missing=sum(x is not None and y is None for x,y in zip(a,b))
  rows=[abs(x-y).mean() for x,y in zip(a,b) if x is not None and y is not None]
  assert len(rows)>260
  results[name]=dict(missing=missing,mae=round(float(np.mean(rows)),2),p95=round(float(np.percentile(rows,95)),2))
 return results
if __name__=='__main__':
 for x in sys.argv[1:]:
  print(x,inspect(Path(x)/'Gakumas_Mod/src/Actor/boots.png'))
