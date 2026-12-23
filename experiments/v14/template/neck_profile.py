import numpy as np
def loft(top, bottom, s):
    top = np.asarray(top, dtype=np.float64)
    bottom = np.asarray(bottom, dtype=np.float64)
    s = np.asarray(s, dtype=np.float64)
    N = top.shape[0]
    t = s.reshape(-1, 1)
    # 外层框架重采样到27环，端点严格固定，内部用平滑步进
    def smooth_step(x):
        return x * x * (3.0 - 2.0 * x)
    ts = smooth_step(np.clip(t, 0.0, 1.0))
    # 轻微自然收腰：中段半径略缩，不改变端点
    waist = 1.0 - 0.13 * np.sin(np.pi * t)**0.85
    # 中心插值（上口→下口）
    c_top = top.mean(axis=0)
    c_bot = bottom.mean(axis=0)
    center = c_top * (1.0 - ts) + c_bot * ts
    # 相对中心的偏移，按腰围缩放
    rel_top = top - c_top
    rel_bot = bottom - c_bot
    rel = rel_top * (1.0 - ts) + rel_bot * ts
    rel = rel * waist
    q = center + rel
    # z 严格线性：用上下口 z 的线性插值覆盖
    q[:,2]=top[:,2]*(1-s)+bottom[:,2]*s
    x=float(np.clip((s-.13)/.87,0,1))
    x=float(s)
    return q,1-x,.65*x*(1-x)

def duplicate(q,head,shoulder,neck):
 return (np.any(np.asarray(head)>.05) and np.max(abs(q[:,0]))<shoulder*.65 and q[:,2].min()>neck-shoulder and q[:,2].max()>neck)
