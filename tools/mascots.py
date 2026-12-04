"""
Claude Wrapped mascots: one soft 3D blob character per personality, each with its own props.

Render all twelve (Blender 4.2+ / 5.x, Cycles):
    blender -b -P tools/mascots.py -- assets/mascots
Render some:
    blender -b -P tools/mascots.py -- assets/mascots owl detective
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'assets/mascots')
ONLY = set(argv[1:])
SIZE = 640

# body gradient (bottom -> top) per personality, matching the colors used on the slides
PERSONAS = {
    'architect':   ('#FF6B35', '#FFD23F'),
    'owl':         ('#5B2EFF', '#00E5FF'),
    'lark':        ('#FF5D8F', '#FFB703'),
    'delegator':   ('#00C2A8', '#B4FF39'),
    'shipper':     ('#FF3D71', '#FFC93C'),
    'toolsmith':   ('#7B2FF7', '#F72585'),
    'marathoner':  ('#0EAD69', '#3BCEAC'),
    'speedrunner': ('#3A86FF', '#FF006E'),
    'wordsmith':   ('#D62839', '#FFA94D'),
    'detective':   ('#1B9E93', '#7DF0E4'),
    'explorer':    ('#FB8500', '#2EC4FF'),
    'diplomat':    ('#FF2E7E', '#FF9EC4'),
}

def hexrgb(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, a)

# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    try: sc.render.image_settings.media_type = 'IMAGE'
    except Exception: pass
    sc.render.image_settings.file_format = 'WEBP'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.quality = 88
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.08, 0.07, 0.1, 1); bg.inputs[1].default_value = 0.6
    return sc

def mat(name, color, rough=0.4, metal=0.0, coat=0.0, emit=0.0, alpha=1.0, transmission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = hexrgb(color) if isinstance(color, str) else color
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if coat: p.inputs['Coat Weight'].default_value = coat
    if emit:
        p.inputs['Emission Color'].default_value = hexrgb(color); p.inputs['Emission Strength'].default_value = emit
    if transmission: p.inputs['Transmission Weight'].default_value = transmission
    if alpha < 1: p.inputs['Alpha'].default_value = alpha
    return m

def gradient_mat(c1, c2):
    m = bpy.data.materials.new('body'); m.use_nodes = True; nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[0].color = hexrgb(c1)
    ramp.color_ramp.elements[1].position = 0.95; ramp.color_ramp.elements[1].color = hexrgb(c2)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.32
    p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.08
    p.inputs['Subsurface Weight'].default_value = 0.15
    p.inputs['Subsurface Radius'].default_value = (0.4, 0.2, 0.15)
    return m

def smooth(o, levels=2):
    for poly in o.data.polygons: poly.use_smooth = True
    if levels:
        s = o.modifiers.new('sub', 'SUBSURF'); s.levels = s.render_levels = levels
    return o

def add(o, m):
    o.data.materials.append(m); return o

def sphere(loc, scale, m, rot=(0, 0, 0), seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = scale; return smooth(add(o, m), 1)

def cyl(loc, r, depth, m, rot=(0, 0, 0), verts=64, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; add(o, m)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 4
    for poly in o.data.polygons: poly.use_smooth = True
    return o

def cone(loc, r1, r2, depth, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; return smooth(add(o, m), 0)

def torus(loc, R, r, m, rot=(0, 0, 0), arc=None, above=False):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=72, minor_segments=18, location=loc, rotation=rot)
    o = bpy.context.object
    if arc is not None:  # keep only the arc below (or above) the cut on local y
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y < arc if above else v.co.y > arc)], context='VERTS')
        bm.to_mesh(o.data); bm.free()
    return smooth(add(o, m), 1)

def box(loc, size, m, rot=(0, 0, 0), bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size; add(o, m)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 5
    for poly in o.data.polygons: poly.use_smooth = True
    return o

def prism(points, depth, loc, m, rot=(0, 0, 0)):
    me = bpy.data.meshes.new('p'); bm = bmesh.new()
    vs = [bm.verts.new((x, 0, y)) for x, y in points]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    b = o.modifiers.new('bev', 'BEVEL'); b.width = 0.015; b.segments = 3
    return add(o, m)

# ------------------------------------------------------------------ the character
def character(key, c1, c2):
    M = {
        'body': gradient_mat(c1, c2),
        'white': mat('white', '#FFFFFF', 0.25, coat=0.5),
        'ink': mat('ink', '#141218', 0.2, coat=0.8),
        'shine': mat('shine', '#FFFFFF', 0.1, emit=4),
        'blush': mat('blush', '#FF6FA0', 0.6, alpha=0.75),
    }
    # body: a soft, slightly pear-shaped blob
    body = sphere((0, 0, 1.0), (1.0, 0.92, 0.95), M['body'], seg=64)
    body.modifiers['sub'].levels = 2
    # eyes
    for sx in (-1, 1):
        sphere((0.34 * sx, -0.8, 1.16), (0.19, 0.12, 0.23), M['white'])
        sphere((0.34 * sx, -0.9, 1.13), (0.115, 0.07, 0.14), M['ink'])
        sphere((0.34 * sx + 0.045, -0.965, 1.2), (0.035, 0.02, 0.04), M['shine'])
        sphere((0.56 * sx, -0.72, 0.92), (0.12, 0.04, 0.07), M['blush'])
    # smile
    torus((0, -0.9, 0.92), 0.14, 0.032, M['ink'], rot=(math.radians(90), 0, 0), arc=-0.02)
    bpy.context.object.scale = (1, 1, 1)
    # arms and feet
    sphere((-0.98, -0.05, 0.82), (0.17, 0.17, 0.34), M['body'], rot=(0, math.radians(-28), 0))
    arm_r = sphere((0.95, -0.25, 0.98), (0.17, 0.17, 0.34), M['body'], rot=(math.radians(-35), math.radians(40), 0))
    feet = [sphere((0.38 * sx, -0.25, 0.1), (0.26, 0.34, 0.14), M['body']) for sx in (-1, 1)]
    HAND = Vector((1.2, -0.48, 1.2))
    build_props(key, M, HAND, feet)

def build_props(key, M, HAND, feet):
    top = 1.85
    if key == 'architect':
        y = mat('hat', '#FFD23F', 0.3, coat=0.6)
        sphere((0, 0, top - 0.12), (0.66, 0.66, 0.5), y)
        cyl((0, -0.05, top - 0.16), 0.8, 0.06, y, bevel=0.02)
        box((0, 0, top + 0.18), (0.12, 0.9, 0.08), y, bevel=0.03)
        bp = mat('bp', '#2F6BFF', 0.5); rr = (math.radians(20), math.radians(-30), 0)
        cyl(HAND + Vector((0, -0.05, 0.1)), 0.1, 0.9, bp, rot=rr)
        for d in (-0.44, 0.44):
            off = Vector((0, 0, d)); off.rotate(__import__('mathutils').Euler(rr))
            cyl(HAND + Vector((0, -0.05, 0.1)) + off, 0.07, 0.02, M['white'], rot=rr)
    elif key == 'owl':
        tuft = M['body']
        for sx in (-1, 1):
            cone((0.55 * sx, 0.05, top - 0.12), 0.22, 0.0, 0.55, tuft, rot=(0, math.radians(25 * sx), 0))
        g = mat('frame', '#FFC93C', 0.2, metal=1)
        for sx in (-1, 1): torus((0.34 * sx, -0.86, 1.15), 0.26, 0.035, g, rot=(math.radians(90), 0, 0))
        cyl((0, -0.9, 1.2), 0.025, 0.18, g, rot=(0, math.radians(90), 0))
        moon = mat('moon', '#FFF2A8', 0.4, emit=1.5)
        crescent = [(0.24 * math.cos(t), 0.24 * math.sin(t)) for t in [math.radians(a) for a in range(-110, 111, 10)]]
        crescent += [(0.08 + 0.17 * math.cos(t), 0.17 * math.sin(t)) for t in [math.radians(a) for a in range(95, -96, -10)]]
        prism(crescent, 0.08, HAND + Vector((0.05, -0.1, 0.25)), moon, rot=(0, math.radians(-20), math.radians(180)))
    elif key == 'lark':
        f = mat('feather', '#FFE066', 0.4, coat=0.3)
        for i, a in enumerate((-25, 0, 25)):
            sphere((0.12 * (i - 1), 0.05, top + 0.02), (0.07, 0.06, 0.3), f, rot=(0, math.radians(a), 0))
        mug = mat('mug', '#FFFFFF', 0.3, coat=0.6)
        cyl(HAND + Vector((0, -0.05, 0.12)), 0.17, 0.32, mug, bevel=0.02)
        torus(HAND + Vector((0.2, -0.05, 0.12)), 0.09, 0.03, mug, rot=(math.radians(90), 0, 0))
        cyl(HAND + Vector((0, -0.05, 0.27)), 0.14, 0.02, mat('coffee', '#5A3A22', 0.2))
    elif key == 'delegator':
        k = mat('headset', '#18161C', 0.3, coat=0.5)
        torus((0, 0, 1.0), 1.07, 0.05, k, rot=(math.radians(90), 0, 0), arc=0.15, above=True)
        for sx in (-1, 1): cyl((1.04 * sx, 0, 1.15), 0.2, 0.14, k, rot=(0, math.radians(90), 0), bevel=0.03)
        cyl((-0.82, -0.55, 0.98), 0.025, 0.75, k, rot=(math.radians(-70), 0, math.radians(-40)))
        sphere((-0.55, -0.85, 0.92), (0.07, 0.07, 0.07), mat('mic', '#B4FF39', 0.3, emit=0.6))
        box(HAND + Vector((-0.05, -0.12, 0.05)), (0.42, 0.04, 0.55), mat('clip', '#C68B59', 0.6), rot=(0, math.radians(-12), math.radians(-18)))
        box(HAND + Vector((-0.06, -0.15, 0.03)), (0.34, 0.01, 0.42), M['white'], rot=(0, math.radians(-12), math.radians(-18)))
        box(HAND + Vector((-0.05, -0.13, 0.32)), (0.16, 0.05, 0.06), mat('clipm', '#C9CED6', 0.25, metal=1), rot=(0, math.radians(-12), math.radians(-18)))
    elif key == 'shipper':
        cap = mat('cap', '#18161C', 0.4, coat=0.3)
        sphere((0, 0.05, top - 0.12), (0.62, 0.62, 0.42), cap)
        box((0, -0.62, top - 0.22), (0.62, 0.42, 0.04), cap, rot=(math.radians(-10), 0, 0), bevel=0.02)
        bx = mat('box', '#C8894D', 0.7)
        box((0.55, -0.95, 0.55), (0.62, 0.5, 0.45), bx, rot=(0, 0, math.radians(-12)))
        box((0.55, -0.95, 0.78), (0.64, 0.12, 0.02), mat('tape', '#E8C77D', 0.4), rot=(0, 0, math.radians(-12)), bevel=0.005)
    elif key == 'toolsmith':
        s = mat('steel', '#C9CED6', 0.25, metal=1)
        cyl(HAND + Vector((0, -0.05, 0.25)), 0.055, 0.8, s, rot=(math.radians(15), math.radians(-20), 0))
        torus(HAND + Vector((0.14, -0.15, 0.68)), 0.13, 0.05, s, rot=(math.radians(90), 0, 0), arc=0.06)
        strap = mat('strap', '#18161C', 0.5)
        torus((0, 0, 1.52), 0.86, 0.05, strap, rot=(0, 0, 0))
        bpy.context.object.scale = (1.02, 0.94, 1)
        lens = mat('lens', '#3AE8FF', 0.05, coat=1, emit=0.5)
        for sx in (-1, 1):
            cyl((0.3 * sx, -0.72, 1.55), 0.17, 0.16, strap, rot=(math.radians(70), 0, 0), bevel=0.02)
            cyl((0.3 * sx, -0.8, 1.58), 0.13, 0.03, lens, rot=(math.radians(70), 0, 0))
    elif key == 'marathoner':
        band = mat('band', '#FFFFFF', 0.5)
        torus((0, 0, 1.5), 0.9, 0.08, band); bpy.context.object.scale = (1.0, 0.93, 1)
        box((0, -0.93, 0.65), (0.46, 0.03, 0.34), M['white'], rot=(math.radians(-14), 0, 0), bevel=0.02)
        sphere((0, -0.97, 0.67), (0.1, 0.02, 0.1), mat('num', '#0EAD69', 0.4))
        shoe = mat('shoe', '#FF3D71', 0.35, coat=0.6)
        for f in feet: f.data.materials[0] = shoe
        sphere(HAND + Vector((0, -0.05, 0.1)), (0.14, 0.14, 0.14), mat('medal', '#FFC93C', 0.2, metal=1))
    elif key == 'speedrunner':
        cap = mat('cap', '#FF006E', 0.4, coat=0.4)
        sphere((0, 0.05, top - 0.12), (0.62, 0.62, 0.42), cap)
        box((0, 0.66, top - 0.2), (0.6, 0.42, 0.04), cap, rot=(math.radians(10), 0, 0), bevel=0.02)
        bolt = [(-0.12, 0.3), (0.12, 0.3), (0.02, 0.06), (0.16, 0.06), (-0.12, -0.32), (-0.02, -0.04), (-0.16, -0.04)]
        prism(bolt, 0.06, (0, -0.98, 0.7), mat('bolt', '#FFE500', 0.3, emit=0.8), rot=(math.radians(-12), 0, 0))
        stop = mat('watch', '#F3EEE3', 0.3, coat=0.6)
        cyl(HAND + Vector((0, -0.05, 0.12)), 0.2, 0.08, stop, rot=(math.radians(80), 0, 0), bevel=0.02)
        cyl(HAND + Vector((0, -0.05, 0.36)), 0.04, 0.12, mat('btn', '#FF006E', 0.3))
    elif key == 'wordsmith':
        b = mat('beret', '#1E1B26', 0.7)
        sphere((0.12, 0.02, top - 0.08), (0.62, 0.6, 0.18), b, rot=(0, math.radians(-14), 0))
        cyl((0.14, 0.02, top + 0.1), 0.03, 0.1, b)
        # a big pencil held at an angle
        import mathutils
        rp = mathutils.Euler((math.radians(-20), math.radians(-35), 0))
        base = HAND + Vector((0.02, -0.12, 0.3)); ax = Vector((0, 0, 1)); ax.rotate(rp)
        cyl(base, 0.075, 0.7, mat('pencil', '#FFC93C', 0.35, coat=0.4), rot=rp, verts=6, bevel=0.01)
        cyl(base + ax * 0.39, 0.075, 0.08, mat('ferrule', '#C9CED6', 0.25, metal=1), rot=rp)
        cyl(base + ax * 0.47, 0.072, 0.1, mat('eraser', '#FF7AA8', 0.6), rot=rp, bevel=0.02)
        cone(base - ax * 0.45, 0.012, 0.075, 0.2, mat('wood', '#F2C894', 0.7), rot=rp)
    elif key == 'detective':
        h = mat('hat', '#8B6B4A', 0.75)
        cyl((0, 0, top), 0.52, 0.42, h, bevel=0.06)
        cyl((0, 0, top - 0.2), 0.9, 0.05, h, bevel=0.02)
        cyl((0, 0, top - 0.12), 0.535, 0.1, mat('hband', '#1E1B26', 0.5))
        g = mat('mg', '#C9A227', 0.25, metal=1)
        torus(HAND + Vector((0, -0.12, 0.42)), 0.24, 0.04, g, rot=(math.radians(90), 0, 0))
        cyl(HAND + Vector((0, -0.12, 0.42)), 0.22, 0.015, mat('glass', '#BFF7F2', 0.02, transmission=1), rot=(math.radians(90), 0, 0))
        cyl(HAND + Vector((0, -0.08, 0.05)), 0.045, 0.42, mat('handle', '#3A2A1E', 0.5))
    elif key == 'explorer':
        k = mat('khaki', '#D8C59A', 0.7)
        sphere((0, 0, top - 0.12), (0.62, 0.62, 0.45), k)
        cyl((0, 0, top - 0.2), 0.95, 0.04, k, bevel=0.02)
        cyl((0, 0, top - 0.1), 0.63, 0.1, mat('hband2', '#6B4F2A', 0.6))
        bk = mat('bino', '#1E1B26', 0.35, coat=0.4)
        for sx in (-1, 1): cyl((0.14 * sx, -0.92, 0.42), 0.11, 0.3, bk, rot=(math.radians(80), 0, 0), bevel=0.02)
        torus((0, -0.45, 0.72), 0.6, 0.018, bk, rot=(math.radians(50), 0, 0))
        sphere(HAND + Vector((0, -0.05, 0.12)), (0.16, 0.06, 0.16), mat('compass', '#C9A227', 0.2, metal=1))
    elif key == 'diplomat':
        k = mat('silk', '#141218', 0.25, coat=0.8)
        cyl((0, 0, top + 0.22), 0.42, 0.75, k, bevel=0.03)
        cyl((0, 0, top - 0.14), 0.72, 0.05, k, bevel=0.02)
        cyl((0, 0, top - 0.04), 0.425, 0.12, mat('ribbon', '#FF5C8A', 0.4))
        for sx in (-1, 1): cone((0.16 * sx, -0.86, 0.44), 0.14, 0.03, 0.3, k, rot=(0, math.radians(90 * sx), 0))
        sphere((0, -0.89, 0.44), (0.06, 0.05, 0.06), k)
        heart = [(0, -0.22)] + [(0.2 * math.sin(t) ** 3 * 1.3, 0.16 * math.cos(t) - 0.06 * math.cos(2 * t) - 0.02 * math.cos(3 * t) - 0.01 * math.cos(4 * t)) for t in [i / 40 * 2 * math.pi for i in range(1, 40)]]
        prism(heart, 0.08, HAND + Vector((0, -0.1, 0.3)), mat('heart', '#FF3EA5', 0.3, emit=0.6))

# ------------------------------------------------------------------ camera, light, ground
def stage(c1, c2):
    # no ground plane: the page adds its own soft shadow, so the PNG stays fully transparent around the character
    cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 70
    cam = bpy.data.objects.new('cam', cam_data); bpy.context.collection.objects.link(cam)
    cam.location = (2.4, -7.2, 2.6)
    tgt = bpy.data.objects.new('tgt', None); bpy.context.collection.objects.link(tgt); tgt.location = (0.15, 0, 1.12)
    t = cam.constraints.new('TRACK_TO'); t.target = tgt; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    def light(name, loc, energy, color=(1, 1, 1), size=3):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.color = color; d.size = size
        o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.location = loc
        tc = o.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    light('key', (-3.5, -4.5, 5), 900, size=4)
    light('fill', (4, -3, 2), 250, size=4)
    light('rim', (1.5, 4, 3.5), 700, hexrgb(c2)[:3], size=3)
    light('top', (0, 0, 6), 200, size=5)

os.makedirs(OUT, exist_ok=True)
for key, (c1, c2) in PERSONAS.items():
    if ONLY and key not in ONLY: continue
    sc = reset(); character(key, c1, c2); stage(c1, c2)
    sc.render.filepath = os.path.join(OUT, key + '.webp')
    bpy.ops.render.render(write_still=True)
    print('rendered', key)
