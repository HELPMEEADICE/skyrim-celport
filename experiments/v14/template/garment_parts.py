import numpy as np
from scipy.spatial import cKDTree
import json

def segment(p,t,islands,weights,base,here):
 ids=[np.unique(t[r]) for r in islands]
 labels=[base(r) for r in islands]
 size=np.array([np.ptp(p[i,2]) for i in ids])
 low=np.array([p[i,2].min() for i in ids]);high=low+size
 def support(i,names):
  return np.mean([sum(x for b,x in weights[j].items() if any(n in b for n in names)) for j in ids[i]])
 leg=[support(i,('Calf','Foot','Toe')) for i in range(len(ids))]
 foot=[support(i,('Foot','Toe')) for i in range(len(ids))]
 # Grow from grounded surfaces. Long leg panels are resampled separately.
 seeds={i for i,l in enumerate(labels) if l=='shoe' or (low[i]<.035 and foot[i]>.55)}
 if not seeds:raise ValueError('no grounded footwear')
 # Do not turn long stockings or garters into rigid footwear.
 roles={i:'grounded' for i in seeds}
 for i in seeds:labels[i]='shoe'
 surface=cKDTree(p[np.concatenate([ids[i] for i in seeds])])
 for i in range(len(ids)):
  if i not in seeds and leg[i]>.55 and size[i]<.10 and surface.query(p[ids[i]])[0].min()<.018:
   labels[i]='shoe';roles[i]='trim'
 # Follow welded leg seams across split thigh and stocking material islands.
 for _ in range(len(ids)):
  anchors=[ids[i] for i,l in enumerate(labels) if l=='leg']
  if not anchors:break
  tree=cKDTree(p[np.concatenate(anchors)])
  add=[]
  for i,l in enumerate(labels):
   if l!='skirt' or low[i]>.72 or high[i]>.88:continue
   if support(i,('Thigh','Calf'))>.55 and (tree.query(p[ids[i]])[0]<.0002).sum()>=4:add.append(i)
  if not add:break
  for i in add:labels[i]='leg';roles[i]='leg_seam'
 # Isolated hanging panels inherit the adjacent garment, never the palm proxy.
 for kind in ['skirt','top']:
  anchor=[ids[i] for i,l in enumerate(labels) if l==kind and len(ids[i])>100]
  if not anchor:continue
  tree=cKDTree(p[np.concatenate(anchor)])
  for i,l in enumerate(labels):
   if l=='leg' and leg[i]<.25 and size[i]<.16 and tree.query(p[ids[i]])[0].min()<.025:
    labels[i]=kind;roles[i]='pendant'
 report=[dict(index=i,label=l,role=roles.get(i,l),count=len(ids[i]),z=[float(low[i]),float(high[i])],foot=float(foot[i]),lower=float(leg[i])) for i,l in enumerate(labels)]
 (here/'segments.json').write_text(json.dumps(report,indent=1))
 from collections import Counter
 print('semantic parts',Counter(roles.values()))
 return {k:[r for r,l in zip(islands,labels) if l==k] for k in ['shoe','sock','skirt','top','leg','hand']}
