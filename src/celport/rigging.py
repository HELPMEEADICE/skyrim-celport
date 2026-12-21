from .geometry import smooth, weight


def loft(obj, parent, child):
    """Transfer only the hand influence. Preserve forearm contributions."""
    a = obj.vertex_groups.get(parent)
    if not a:
        return
    b = obj.vertex_groups.get(child) or obj.vertex_groups.new(name=child)
    for v in obj.data.vertices:
        i = v.index
        total = weight(obj, i, parent) + weight(obj, i, child)
        if not total:
            continue
        t = 0 if weight(obj, i, "CP_wrist") else smooth(weight(obj, i, "CP_Palm"))
        a.add([i], total * (1 - t), "REPLACE")
        b.add([i], total * t, "REPLACE")


def rigid(obj, selection, bone, bones):
    group = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
    for g in obj.vertex_groups:
        if g.name in bones:
            g.remove(selection)
    group.add(selection, 1, "REPLACE")


def bind(obj, rig, c):
    bones = rig.data.bones
    for hand in c["hands"]:
        if obj.vertex_groups.get("CP_Palm"):
            loft(obj, bones[hand].parent.name, hand)
    for g in list(obj.vertex_groups):
        if g.name.startswith("CP_Rigid_"):
            bone = g.name.removeprefix("CP_Rigid_")
            if bone not in bones:
                raise ValueError(bone)
            ids = [
                v.index
                for v in obj.data.vertices
                if weight(obj, v.index, g.name) > 0.5 and not weight(obj, v.index, "CP_Knee")
            ]
            if ids:
                rigid(obj, ids, bone, bones)
    if obj.name in c["shoes"] and c["shoe_modes"][c["shoes"].index(obj.name)] == "rigid":
        bone = c["bindings"][obj.name]
        if bone not in bones:
            raise ValueError(bone)
        rigid(obj, list(range(len(obj.data.vertices))), bone, bones)
    if any(
        not any(obj.vertex_groups[g.group].name in bones and g.weight > 0 for g in v.groups)
        for v in obj.data.vertices
    ):
        raise ValueError(f"unbound vertex in {obj.name}")
    for mod in list(obj.modifiers):
        if mod.type == "ARMATURE":
            obj.modifiers.remove(mod)
    obj.modifiers.new("Skin", "ARMATURE").object = rig
