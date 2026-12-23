import numpy as np

def offset(span,height,pivot,target_height):
    if min(span,height,pivot)<=0 or not np.isfinite([span,height,pivot,target_height]).all():
        raise ValueError('invalid shoulder landmarks')
    return span/height*(target_height)/2-pivot

def fit(v,source,arms,upper,elbow,smooth):
    from automap import xyz,rig
    src=lambda k:np.array([xyz[s+k] for s in ('left','right')])
    dst=lambda k:np.array([next(m[:3,3] for n,m in rig.items() if n.startswith('NPC '+s+' '+k+' [')) for s in 'LR'])
    a=src('UpperArm')
    p=dst('UpperArm')
    dx=offset(np.ptp(a[:,0]),a[:,2].mean()-src('Foot')[:,2].mean(),np.ptp(p[:,0])/2,p[:,2].mean()-dst('Foot')[:,2].mean())
    q=np.array(v,float,copy=True)
    x,z=q[:,0],q[:,2]
    # Translate the cap rather than compressing the garment's thickness.
    # Use the available run to the sleeve edge. Keep the protected core intact.
    band=(z>=105)&(z<=110)
    edge=min([np.percentile(np.abs(x[band & (x*side>0)]),99) for side in (-1,1)
              if np.any(band & (x*side>0))] or [abs(upper[0])])
    run=max(3.8,min(abs(dx)*8.5,edge-5.2))
    w=smooth(abs(x),5.2,5.2+run)*smooth(z,90,102)*smooth(120-z,0,6)
    q[:,0]+=np.sign(x)*dx*w
    return q
