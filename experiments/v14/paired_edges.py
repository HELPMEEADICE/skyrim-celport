"""Read-only paired-static diagnostic. No changes to the validation program."""
import sys
from pathlib import Path
base=Path.cwd()
__file__=str(base/'Gakumas_Mod/src/Actor/pipeline.py')
exec((base/'template/pipeline.py').read_text('utf8'))
for wt in (0,1):
 x,t,*_=known(base/f'before_{wt}.nif','RevueJacket')
 y,f,*_=known(M/'clothes'/f'RevueOutfit_{wt}.nif','RevueJacket')
 if not np.array_equal(t,f):
  print('topology changed, cannot compare edge indices')
  continue
 edges=np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])
 length=lambda v:np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
 keep=length(x)>.04
 ratios=length(y)[keep]/length(x)[keep]
 bad=(ratios<.64)|(ratios>1.32)
 print('weight',wt,'paired static stretch p0.5/p99.5',np.percentile(ratios,[.5,99.5]),'outside',bad.sum(),'of',len(ratios))
 if not bad.any():continue
 locations=x[edges[keep][bad]].mean(1)
 print('outlier median |xyz|',np.median(abs(locations),axis=0).round(3))
 for i in np.unique([ratios.argmin(),ratios.argmax()]):
  pair=edges[keep][i]
  print(pair,round(ratios[i],5),'before',x[pair].round(3).tolist(),'after',y[pair].round(3).tolist())
