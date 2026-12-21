"""FRTRI003 for a triangulated mesh with split UV seams."""

import math
import struct


def encode(vertices, faces, uv, deltas):
    n = len(vertices)
    if n != len(uv) or not n or not faces:
        raise ValueError("topology")
    blob = bytearray(b"FRTRI003")
    blob.extend(struct.pack("<14I", n, len(faces), 0, 0, 0, n, 1, len(deltas), 0, 0, 0, 0, 0, 0))
    for f in faces:
        if len(set(f)) != 3 or min(f) < 0 or max(f) >= n:
            raise ValueError("triangle")
    for group, fmt in [(vertices, "<3f"), (faces, "<3I"), (uv, "<2f"), (faces, "<3I")]:
        for row in group:
            blob.extend(struct.pack(fmt, *row))
    for name, offsets in deltas.items():
        if len(offsets) != n or not all(len(v) == 3 for v in offsets):
            raise ValueError(name)
        values = [x for v in offsets for x in v]
        peak = max(map(abs, values))
        if not math.isfinite(peak) or peak < 1e-7:
            raise ValueError(f"inactive key {name}")
        scale = peak / 32767
        label = name.encode("ascii") + bytes(1)
        blob.extend(struct.pack("<I", len(label)) + label + struct.pack("<f", scale))
        blob.extend(struct.pack(f"<{3 * n}h", *(round(x / scale) for x in values)))
    return bytes(blob)


def from_mesh(obj, mapping):
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = [None] * len(mesh.vertices)
    for loop in mesh.loops:
        i = loop.vertex_index
        u, v = mesh.uv_layers.active.data[loop.index].uv
        if coords[i] and coords[i] != (u, 1 - v):
            raise ValueError("split face UV seams before export")
        coords[i] = (u, 1 - v)
    keys = mesh.shape_keys.key_blocks
    base = [v.co.copy() for v in keys[0].data]
    offsets = {}
    for label, recipe in mapping.items():
        offsets[label] = [
            sum(((keys[k].data[i].co - p) * weight for k, weight in recipe.items()), p * 0)
            for i, p in enumerate(base)
        ]
    return encode(base, [tuple(t.vertices) for t in mesh.loop_triangles], coords, offsets)
