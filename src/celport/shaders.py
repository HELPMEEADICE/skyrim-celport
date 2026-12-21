"""Inspect existing PyNifly materials. Create an optional reversed hull."""

from .geometry import move, weight


def inspect(obj, gloss):
    if not obj.data.materials:
        raise ValueError(f"missing material {obj.name}")
    for mat in obj.data.materials:
        if not mat:
            raise ValueError("empty material slot")
        if mat.get("BS_Shader_Block_Name") == "BSLightingShaderProperty":
            if mat.node_tree:
                for node in mat.node_tree.nodes:
                    if "Glossiness" in node.inputs:
                        node.inputs["Glossiness"].default_value = gloss
            mat.use_backface_culling = True


def outline(obj, width, material):
    result = obj.copy()
    result.data = obj.data.copy()
    result.data.materials.clear()
    material.use_backface_culling = True
    result.data.materials.append(material)
    normals = [v.normal.copy() for v in obj.data.vertices]
    for v in obj.data.vertices:
        fade = 1 - max(
            weight(obj, v.index, "CP_" + key) for key in ("wrist", "neck", "ankle", "Fade")
        )
        move(result, v.index, normals[v.index] * width * fade)
    result.data.flip_normals()
    for poly in result.data.polygons:
        poly.material_index = 0
    return result
