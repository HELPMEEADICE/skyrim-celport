"""Executed in a dedicated Blender process."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import functools
import operator

from celport import geometry, morphs, rigging, shaders


def finished(status):
    if "FINISHED" not in status:
        raise RuntimeError(str(status))


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def enable(module):
    finished(bpy.ops.preferences.addon_enable(module=module))


def import_source(path):
    if path.suffix.lower() == ".pmx":
        enable(job["addons"]["mmd"])
        finished(bpy.ops.mmd_tools.import_model(filepath=str(path)))
    else:
        finished(bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False))


def report():
    if not meshes():
        raise ValueError("empty scene")
    return {
        "objects": {
            o.name: {
                "vertices": len(o.data.vertices),
                "triangles": sum(len(p.vertices) - 2 for p in o.data.polygons),
                "keys": list(o.data.shape_keys.key_blocks.keys()) if o.data.shape_keys else [],
                "materials": [m.name for m in o.data.materials if m],
            }
            for o in meshes()
        },
        "bones": {
            a.name: len(a.data.bones) for a in bpy.context.scene.objects if a.type == "ARMATURE"
        },
        "missing": [
            i.name
            for i in bpy.data.images
            if i.source == "FILE"
            and not i.packed_file
            and not Path(bpy.path.abspath(i.filepath)).is_file()
        ],
    }


def build():
    finished(bpy.ops.wm.open_mainfile(filepath=paths["rig"], load_ui=False, use_scripts=False))
    rig = bpy.data.objects[c["armature"]]
    if len(rig.data.bones) != c["skeleton_nodes"]:
        raise ValueError("unexpected bone count")
    for name in c["hands"]:
        rig.pose.bones[name].scale *= c["hand_scale"]
    before = set(bpy.data.objects)
    import_source(Path(paths["source"]))
    imported = [o for o in meshes() if o not in before]
    rot = Matrix.Identity(4)
    for axis, angle in zip("XYZ", c["rotation_degrees"]):
        rot = Matrix.Rotation(math.radians(angle), 4, axis) @ rot
    zs = [(rot @ o.matrix_world @ v.co).z for o in imported for v in o.data.vertices]
    scale = c["height"] * c["units_per_metre"] / (max(zs) - min(zs))
    for o in imported:
        matrix = (
            Matrix.Scale(scale, 4) @ Matrix.Translation((0, 0, -min(zs))) @ rot @ o.matrix_world
        )
        o.data = o.data.copy()
        o.data.transform(matrix, shape_keys=True)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        for old, new in c.get("bones", {}).items():
            if old in o.vertex_groups:
                o.vertex_groups[old].name = new
    objects = {
        name: bpy.data.objects[name]
        for name in functools.reduce(operator.iadd, c["parts"].values(), [])
    }
    for o in objects.values():
        if o.matrix_world != Matrix.Identity(4):
            raise ValueError("apply template transforms")
        geometry.fit(o, c)
        rigging.bind(o, rig, c)
        if o.name in c.get("materials", {}):
            slots = c["materials"][o.name]
            if len(slots) != len(o.data.materials):
                raise ValueError("material slot count")
            for i, key in enumerate(slots):
                o.data.materials[i] = bpy.data.materials[key]
        shaders.inspect(o, c.get("gloss", 9.0))
    for shoe in c["shoes"]:
        geometry.ground(objects[shoe])
    for name, n in {"neck": 26, "wrist": 40, "ankle": 40}.items():
        a, b = c["seams"][name]
        geometry.lock(objects[a], objects[b], name, n)
    (out / "head.tri").write_bytes(morphs.from_mesh(objects[c["head"]], c["morphs"]))
    for part, names in c["parts"].items():
        bpy.ops.object.select_all(action="DESELECT")
        for name in names:
            obj = objects[name]
            obj.select_set(True)
            if name in c.get("outline", {}):
                width, material = c["outline"][name]
                hull = shaders.outline(obj, width, bpy.data.materials[material])
                bpy.context.collection.objects.link(hull)
                hull.select_set(True)
        bpy.context.view_layer.objects.active = objects[names[0]]
        finished(
            bpy.ops.export_scene.pynifly(
                filepath=str(out / (part + ".nif")),
                target_game="SKYRIMSE",
                export_pose=c["hand_scale"] != 1,
            )
        )


def readback():
    variants = {}
    for part in c["parts"]:
        path = out / (part + ".nif")
        if not path.is_file():
            raise FileNotFoundError(part)
        before = set(meshes())
        finished(bpy.ops.import_scene.pynifly(filepath=str(path)))
        variants[part] = set(meshes()) - before
        if not variants[part]:
            raise ValueError("empty NIF")
    scene = bpy.context.scene
    points = [o.matrix_world @ v.co for o in meshes() for v in o.data.vertices]
    low, high = [Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max)]
    center = (low + high) / 2
    span = (high - low).length
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = span * 1.1
    scene.camera.data.clip_end = span * 10
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.display.shading.color_type = "TEXTURE"
    for label, axis in {"front": (0, -1, 0), "side": (1, 0, 0), "back": (0, 1, 0)}.items():
        direction = Vector(axis)
        scene.camera.location = center + direction * span * 2
        scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        for look, parts in c.get("looks", {"full": list(variants)}).items():
            for part, objects in variants.items():
                for obj in objects:
                    obj.hide_render = part not in parts
            scene.render.filepath = str(out / (look + "_" + label + ".png"))
            finished(bpy.ops.render.render(write_still=True))


stage, file = sys.argv[sys.argv.index("--") + 1 :]
out = Path(file).parent
job = json.loads(Path(file).read_text("utf8"))
paths, c = job["paths"], job["character"]
bpy.ops.wm.read_factory_settings(use_empty=True)
if stage == "audit":
    import_source(Path(paths["source"]))
else:
    enable(job["addons"]["nif"])
    if stage == "geometry":
        build()
    else:
        readback()
(out / (stage + ".json")).write_text(json.dumps(report(), ensure_ascii=False), encoding="utf8")
