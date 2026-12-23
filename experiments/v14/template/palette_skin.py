import numpy as np
def adjust(rgb, key, stats, target):
    rgb = np.asarray(rgb, dtype=np.float32)
    t = np.asarray(target, dtype=np.float32)

    # 每个部位的中值
    keys = ['neck', 'body', 'hands', 'feet']
    m = {k: np.asarray(stats.get(k, target), dtype=np.float32) for k in keys}

    # 接缝参考色（各接缝像素的公共RGB）
    seam = np.asarray(stats['seam'],dtype=np.float32)

    # 构造一条连续分段映射：分段点依次为 接缝色 -> neck -> body -> hands/feet -> face(target)
    # 使用单调的顺序，确保各段连续
    anchors = np.stack([seam, m['neck'], m['body'], m['hands'], m['feet'], t], axis=0)  # (6,3)

    # 对每个通道独立做分段线性映射
    out = rgb.copy()
    for c in range(3):
        a = anchors[:, c]
        # 排序锚点值以保证映射单调（避免通道顺序混乱）
        order = np.argsort(a, kind='stable')
        a_sorted = a[order]
        # 目标值：把每个锚点投影到 target[c] 附近
        # 接缝->目标，neck/body/hands/feet 都拉向 target 并保留微小差异
        tgt_vals = np.empty(len(a_sorted), dtype=np.float32)
        # 映射后的锚点目标值：全部收缩到 target[c] 附近的小区间
        # 接缝色严格映射到 target[c]
        orig_sorted = anchors[order, c]
        for i in range(len(a_sorted)):
            if abs(orig_sorted[i] - seam[c]) < 1e-3:
                tgt_vals[i] = t[c]
            else:
                # 部位中值向 target 收缩，保留 1.5 以内偏差，防止色块完全压平
                delta = orig_sorted[i] - seam[c]
                tgt_vals[i] = t[c] + np.clip(delta * 0.05, -1.5, 1.5)

        # 保证 tgt_vals 单调递增（按 a_sorted 顺序）
        tgt_vals = np.maximum.accumulate(tgt_vals)

        # 分段线性插值 + 两端线性外推
        x = rgb[..., c]
        # np.interp 需要 xp 递增
        if a_sorted[0] == a_sorted[-1]:
            out[..., c] = t[c]
            continue
        y = np.interp(x, a_sorted, tgt_vals)
        # 端点外推：保持斜率连续（用最近一段斜率）
        # 低端外推
        lo_slope = (tgt_vals[1] - tgt_vals[0]) / max(a_sorted[1] - a_sorted[0], 1e-3)
        mask_lo = x < a_sorted[0]
        y[mask_lo] = tgt_vals[0] + (x[mask_lo] - a_sorted[0]) * lo_slope
        # 高端外推
        hi_slope = (tgt_vals[-1] - tgt_vals[-2]) / max(a_sorted[-1] - a_sorted[-2], 1e-3)
        mask_hi = x > a_sorted[-1]
        y[mask_hi] = tgt_vals[-1] + (x[mask_hi] - a_sorted[-1]) * hi_slope

        out[..., c] = y

    return np.clip(out, 0.0, 255.0).astype(np.float32)
