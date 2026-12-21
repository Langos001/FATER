# SPDX-License-Identifier: GPL-3.0-or-later
"""Build render and studio proxies without dropping strand geometry."""
import bpy


def particle_instances(models, graph):
    """Snapshot transforms before creating proxies invalidates the dependency graph."""
    emitters = {o for o in models if o.particle_systems}
    result = {}
    if emitters:
        for item in graph.object_instances:
            if not item.is_instance or not item.parent or item.parent.original not in emitters:
                continue
            ps = item.particle_system
            if not ps or item.object.type != 'MESH' or ps.settings.render_type not in {'OBJECT','COLLECTION'}:
                continue
            if any(mod.type=='PARTICLE_SYSTEM' and mod.particle_system==ps and not mod.show_render
                   for mod in item.parent.modifiers):
                continue
            result.setdefault(item.parent.original, {}).setdefault(ps.name, []).append(
                (item.object.original, item.matrix_world.copy()))
    return result


def subjects_for_frame(obj, graph, instances=None):
    systems = (instances or {}).get(obj, {})
    if systems:
        # Share geometry between particles. Each proxy owns its world transform.
        templates = {}
        for particles in systems.values():
            for source, matrix in particles:
                if source not in templates:
                    templates[source] = bpy.data.meshes.new_from_object(
                        source.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
                proxy = bpy.data.objects.new('Particle', templates[source])
                proxy.matrix_world = matrix
                proxy['mp_particle'] = True
                yield proxy
    if systems and all(ps.name in systems for ps in obj.particle_systems):
        if not obj.show_instancer_for_render:
            return
        yield from surface_geometry(obj, graph)
        return
    ev = obj.evaluated_get(graph)
    if obj.particle_systems:
        # Keep Blender's particle modifiers, hair children and instance references.
        proxy = obj.copy()
        proxy.data = obj.data.copy()
        for mod in proxy.modifiers:
            if mod.type=='PARTICLE_SYSTEM' and mod.particle_system.name in systems:
                mod.show_render = mod.show_viewport = False
        proxy.animation_data_clear()
        proxy.parent = None
        proxy.constraints.clear()
        proxy.matrix_world = ev.matrix_world.copy()
        yield proxy
        return

    yield from surface_geometry(obj, graph)


def surface_geometry(obj, graph):
    ev = obj.evaluated_get(graph)
    geo = ev.evaluated_geometry()
    if obj.type in {'MESH', 'CURVES'} and geo.curves and len(geo.curves.curves):
        hair = geo.curves.copy()
        hair.surface = None
        for i, mat in enumerate(list(hair.materials)):
            if mat:
                hair.materials[i] = mat.original
        proxy = bpy.data.objects.new('Strands', hair)
        proxy.matrix_world = ev.matrix_world.copy()
        yield proxy
    if obj.type == 'CURVES' and not geo.mesh:
        return
    if obj.type == 'CURVES':
        mesh = geo.mesh.copy()
    else:
        mesh = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=graph)
    if not mesh or not mesh.polygons:
        if mesh:
            bpy.data.meshes.remove(mesh)
        return
    for i, slot in enumerate(ev.material_slots):
        if i < len(mesh.materials):
            mesh.materials[i] = slot.material.original if slot.material else None
    proxy = bpy.data.objects.new('Subject', mesh)
    proxy.matrix_world = ev.matrix_world.copy()
    yield proxy
