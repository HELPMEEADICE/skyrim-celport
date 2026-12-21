"""Geometry rules independent of the Blender file loader."""

from math import dist


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def pair_ring(a, b, count):
    if len(a) != count or len(b) != count:
        raise ValueError("ring cardinality")
    pairs = [min(range(count), key=lambda i: dist(p, a[i])) for p in b]
    if len(set(pairs)) != count:
        raise ValueError("ambiguous seam correspondence")
    return pairs


def weight(obj, i, name):
    g = obj.vertex_groups.get(name)
    if not g:
        return 0
    return next((v.weight for v in obj.data.vertices[i].groups if v.group == g.index), 0)


def move(obj, i, delta):
    if obj.data.shape_keys:
        for key in obj.data.shape_keys.key_blocks:
            key.data[i].co += delta
    obj.data.vertices[i].co += delta


def fit(obj, c):
    for v in obj.data.vertices:
        i = v.index
        target = v.co.copy()
        target.x *= 1 + (c["shoulder_scale"] - 1) * weight(obj, i, "CP_Shoulder")
        target.x *= 1 + (c["skirt_scale"] - 1) * weight(obj, i, "CP_Skirt")
        target.z *= 1 + (c["vertical_scale"] - 1) * weight(obj, i, "CP_Compress")
        target.z += c["neck_offset"] * weight(obj, i, "CP_NeckLift")
        move(obj, i, target - v.co)


def lock(a, b, name, count):
    def ring(obj):
        return [v for v in obj.data.vertices if weight(obj, v.index, "CP_" + name) > 0.5]

    src, dst = ring(a), ring(b)
    for v, j in zip(dst, pair_ring([x.co for x in src], [x.co for x in dst], count)):
        move(b, v.index, src[j].co - v.co)


def ground(obj):
    z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        d = v.co * 0
        d.z = -z
        move(obj, v.index, d)
