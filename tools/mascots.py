"""
Claude Wrapped mascots: Clawd, the Claude Code pixel critter, rebuilt in 3D voxels and dressed up
for each personality. Fan art: unofficial, not affiliated with Anthropic.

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
    sc.cycles.samples = int(os.environ.get('SAMPLES', 64))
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

# ------------------------------------------------------------------ voxels
# The character is built like a 3D pixel sprite: every part is a set of integer cells on a grid of
# U-sized cubes. x = right, y = depth (negative is the front), z = up. Later parts overwrite earlier
# ones, so a pair of glasses or a bib simply repaints the cells it covers.
U = 0.16
OX, OY = -5, -3          # centres the 10 x 6 body on the origin

def R(a, b): return range(a, b + 1)
def cells(xs, ys, zs): return [(x, y, z) for x in xs for y in ys for z in zs]

FACES = [((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]), ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]),
         ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]), ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
         ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]), ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)])]

def build_voxels(grid, M):
    # one welded shell per material: only faces that touch air (or another material) are kept, so
    # each part reads as one solid, softly bevelled block instead of a pile of cubes
    by_mat = {}
    for c, k in grid.items(): by_mat.setdefault(k, set()).add(c)
    for k, cs in by_mat.items():
        bm = bmesh.new(); vmap = {}
        def v(p):
            if p not in vmap: vmap[p] = bm.verts.new(((p[0] + OX) * U, (p[1] + OY) * U, p[2] * U))
            return vmap[p]
        for (i, j, l) in cs:
            for d, quad in FACES:
                if (i + d[0], j + d[1], l + d[2]) in cs: continue
                try: bm.faces.new([v((i + a, j + b, l + c)) for a, b, c in quad])
                except ValueError: pass
        me = bpy.data.meshes.new(k); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(k, me); bpy.context.collection.objects.link(o)
        b = o.modifiers.new('bev', 'BEVEL'); b.width = 0.035; b.segments = 4; b.limit_method = 'ANGLE'
        b.harden_normals = False
        o.data.materials.append(M[k])

# ------------------------------------------------------------------ the character: Clawd, dressed up
CLAUDE = '#D97757'

def character(key, c1, c2):
    M = {
        'body': mat('body', CLAUDE, 0.42, coat=0.35),
        'eye': mat('eye', '#141218', 0.15, coat=0.9),
        'K': mat('K', '#18161C', 0.35, coat=0.5),        # black accessories
        'W': mat('W', '#F6F3EE', 0.35, coat=0.4),        # white
        'S': mat('S', '#C9CED6', 0.22, metal=1),          # steel
        'G': mat('G', '#FFC93C', 0.2, metal=1),           # gold
        'A': mat('A', c1, 0.35, coat=0.5),                # personality accent
        'B': mat('B', c2, 0.35, coat=0.5),                # personality accent 2
        'E': mat('E', '#FFE34D', 0.3, emit=1.2),          # glowing yellow
    }
    g = {}
    def put(cs, k):
        for c in cs: g[c] = k
    # Clawd: a 10 x 6 x 6 block, a one-pixel arm on each side, four stubby legs, two tall eyes
    put(cells(R(0, 9), R(0, 5), R(2, 7)), 'body')
    put(cells([-1, 10], R(1, 4), R(4, 5)), 'body')
    for x in (1, 3, 6, 8): put(cells([x], R(1, 4), R(0, 1)), 'body')
    put(cells([2, 7], [0], R(5, 6)), 'eye')
    props(key, g, put, M)
    build_voxels(g, M)

def props(key, g, put, M):
    if key == 'architect':        # hard hat + rolled-up blueprint
        put(cells(R(-1, 10), R(-1, 6), [8]), 'E2')
        put(cells(R(0, 9), R(0, 5), [9]), 'E2'); put(cells(R(1, 8), R(1, 4), [10]), 'E2')
        put(cells(R(4, 5), R(0, 5), [11]), 'E2')
        put(cells(R(11, 12), R(1, 2), R(2, 9)), 'B2'); put(cells(R(11, 12), R(1, 2), [10]), 'W')
        M['E2'] = mat('hat', '#FFD23F', 0.3, coat=0.6); M['B2'] = mat('bp', '#2F6BFF', 0.5)
    elif key == 'owl':            # ear tufts, round glasses, a moon
        for xs, tip in ((R(0, 1), 0), (R(8, 9), 9)):
            put(cells(xs, R(1, 4), [8]), 'body'); put(cells([tip], R(2, 3), [9]), 'body')
        for ex in (2, 7):
            put([c for c in cells(R(ex - 1, ex + 1), [-1], R(4, 7)) if not (c[0] == ex and c[2] in (5, 6))], 'G')
        put(cells(R(4, 5), [-1], [6]), 'G')
        moon = [(12, 10), (13, 10), (11, 9), (12, 9), (11, 8), (11, 7), (11, 6), (12, 6), (12, 5), (13, 5)]
        put([(x, y, z) for x, z in moon for y in R(1, 2)], 'E')
        put([(14, 1, 9), (15, 1, 7), (14, 1, 12)], 'E')
    elif key == 'lark':           # sunny tuft + a big mug of coffee
        put(cells([3], R(2, 3), R(8, 9)) + cells([4], R(2, 3), R(8, 11)) + cells([5], R(2, 3), R(8, 10)), 'E')
        put(cells(R(11, 13), R(0, 2), R(3, 6)), 'W'); put([(12, 1, 6)], 'C2')
        put([(14, 1, 3), (15, 1, 3), (15, 1, 4), (15, 1, 5), (14, 1, 6), (15, 1, 6)], 'W')
        put([(12, 1, 8), (13, 1, 9), (12, 1, 10)], 'St')
        M['C2'] = mat('coffee', '#5A3A22', 0.2); M['St'] = mat('steam', '#FFFFFF', 0.3, alpha=0.55)
    elif key == 'delegator':      # call-centre headset + clipboard
        put(cells(R(-1, 10), R(2, 3), [8]), 'K')
        put(cells([-1, 10], R(1, 4), R(6, 7)), 'K')
        put([(-1, 0, 6), (-1, -1, 5), (0, -2, 4), (1, -2, 4)], 'K'); put([(2, -2, 4)], 'B')
        put(cells(R(11, 14), [0], R(2, 8)), 'Cb')
        put(cells(R(12, 13), [-1], R(3, 7)), 'W'); put(cells(R(12, 13), [-1], [4, 6]), 'S')
        put(cells(R(12, 13), [-1], [8]), 'S')
        M['Cb'] = mat('clip', '#C68B59', 0.6)
    elif key == 'shipper':        # cap + a parcel ready to go
        put(cells(R(0, 9), R(0, 5), [8]), 'K'); put(cells(R(1, 8), R(1, 4), [9]), 'K')
        put(cells(R(1, 8), R(-3, -1), [8]), 'K'); put(cells(R(4, 5), R(2, 3), [10]), 'A')
        put(cells(R(11, 14), R(-2, 1), R(1, 4)), 'X')
        put(cells(R(11, 14), R(-1, 0), [4]), 'T'); put(cells([11], R(-1, 0), R(1, 4)), 'T')
        M['X'] = mat('box', '#C8894D', 0.7); M['T'] = mat('tape', '#E8C77D', 0.4)
    elif key == 'toolsmith':      # workshop goggles + a wrench
        put(cells([-1, 10], R(0, 5), [7]), 'K'); put(cells(R(0, 9), [6], [7]), 'K')
        for xs, lx in ((R(1, 3), 2), (R(6, 8), 7)):
            put(cells(xs, [-1], R(7, 8)), 'K'); put(cells([lx], [-1], R(7, 8)), 'Ln')
        put(cells(R(4, 5), [-1], [7]), 'K')
        put(cells([11], R(1, 2), R(2, 9)), 'S'); put(cells(R(10, 12), R(1, 2), [10]), 'S')
        put(cells([10, 12], R(1, 2), [11]), 'S')
        M['Ln'] = mat('lens', '#3AE8FF', 0.05, coat=1, emit=0.8)
    elif key == 'marathoner':     # sweatband, race bib, running shoes, a medal
        put(cells([-1, 10], R(1, 4), R(4, 5)), 'A')
        put(cells(R(3, 6), [-1], R(2, 4)), 'W'); put(cells([5], [-1], R(2, 4)) + [(4, -1, 4)], 'B')
        for x in (1, 3, 6, 8): put(cells([x], R(0, 5), [0]), 'Sh')
        put([c for c in cells(R(11, 15), [1], R(4, 8)) if not (c[0] in (11, 15) and c[2] in (4, 8))], 'G')
        put(cells([13], [0], R(5, 7)) + [(12, 0, 7)], 'E')
        put(cells(R(12, 14), [1], R(9, 10)), 'A'); put(cells([10], R(1, 4), [6]), 'A')
        M['Sh'] = mat('shoe', '#FF3D71', 0.35, coat=0.6)
    elif key == 'speedrunner':    # backwards cap, lightning bolt, stopwatch
        put(cells(R(0, 9), R(0, 5), [8]), 'A'); put(cells(R(1, 8), R(1, 4), [9]), 'A')
        put(cells(R(1, 8), R(6, 8), [8]), 'A')
        put(cells(R(-4, -2), [3], [6]) + cells(R(-5, -3), [3], [4]) + cells(R(-3, -2), [3], [2]), 'B')
        put([(4, -1, 9), (5, -1, 9), (4, -1, 8)], 'E')
        put([c for c in cells(R(11, 13), [1], R(4, 6))], 'W'); put([(12, 0, 5), (12, 0, 6)], 'K')
        put([(12, 1, 7), (12, 1, 8)], 'A'); put([(11, 1, 7)], 'S')
    elif key == 'wordsmith':      # beret + a giant pencil
        put(cells(R(-1, 8), R(-1, 6), [8]), 'K'); put(cells(R(0, 6), R(0, 5), [9]), 'K'); put([(3, 2, 10)], 'K')
        put(cells(R(11, 12), R(1, 2), R(3, 9)), 'E3'); put(cells(R(11, 12), R(1, 2), [2]), 'S')
        put(cells(R(11, 12), R(1, 2), [1]), 'Er'); put(cells(R(11, 12), R(1, 2), [10]), 'Wd')
        put([(11, 1, 11)], 'K')
        M['E3'] = mat('pencil', '#FFC93C', 0.35, coat=0.4); M['Er'] = mat('eraser', '#FF7AA8', 0.6)
        M['Wd'] = mat('wood', '#F2C894', 0.7)
    elif key == 'detective':      # fedora + magnifying glass
        put(cells(R(-1, 10), R(-1, 6), [8]), 'H'); put(cells(R(1, 8), R(0, 5), R(9, 10)), 'H')
        put([c for c in cells(R(1, 8), R(0, 5), [9]) if c[0] in (1, 8) or c[1] in (0, 5)], 'K')
        ring = [c for c in cells(R(11, 14), [0], R(7, 10)) if not (c[0] in (12, 13) and c[2] in (8, 9))]
        put(ring, 'G'); put(cells(R(12, 13), [0], R(8, 9)), 'Gl'); put(cells([11], [0], R(3, 6)), 'Hd')
        M['H'] = mat('hat', '#8B6B4A', 0.75); M['Gl'] = mat('glass', '#BFF7F2', 0.02, transmission=1)
        M['Hd'] = mat('handle', '#3A2A1E', 0.5)
    elif key == 'explorer':       # safari hat, binoculars, a treasure map
        put([c for c in cells(R(-1, 10), R(-1, 6), [8]) if c[0] in R(0, 9) or c[1] in R(0, 5)], 'H')
        put(cells(R(1, 8), R(0, 5), [9]), 'Bd'); put(cells(R(2, 7), R(1, 4), [10]), 'H')
        put([(7, -1, 9), (7, -2, 10), (8, -2, 11)], 'Pt')
        put(cells(R(11, 14), [0], R(4, 8)), 'Mp'); put([(11, -1, 8), (12, -1, 7), (12, -1, 6), (13, -1, 6)], 'Pt'); put([(14, -1, 5)], 'A')
        M['H'] = mat('khaki', '#D8C59A', 0.7); M['Bd'] = mat('band', '#6B4F2A', 0.6)
        M['Ln'] = mat('lens', '#3AE8FF', 0.05, coat=1, emit=0.6); M['Mp'] = mat('map', '#F1E3C2', 0.8)
        M['Pt'] = mat('path', '#2B8A6E', 0.6)
    elif key == 'diplomat':       # top hat, bow tie, a heart
        put(cells(R(0, 9), R(-1, 6), [8]), 'K'); put(cells(R(2, 7), R(1, 4), R(9, 13)), 'K')
        put([c for c in cells(R(2, 7), R(1, 4), [9]) if c[0] in (2, 7) or c[1] in (1, 4)], 'A')
        put([(2, -1, 2), (2, -1, 3), (2, -1, 4), (3, -1, 3), (6, -1, 3), (7, -1, 2), (7, -1, 3), (7, -1, 4)], 'K')
        put([(4, -1, 3), (5, -1, 3)], 'A')
        heart = [(12, 11), (13, 11), (15, 11), (16, 11)] + [(x, 10) for x in R(12, 16)] + [(x, 9) for x in R(12, 16)] + [(x, 8) for x in R(13, 15)] + [(14, 7)]
        put([(x, y, z) for x, z in heart for y in R(1, 2)], 'Hr')
        M['Hr'] = mat('heart', '#FF3EA5', 0.3, emit=0.7)
    for c in [c for c, k in g.items() if k is None]: del g[c]

# ------------------------------------------------------------------ camera, light, ground
def stage(c1, c2):
    # no ground plane: the page adds its own soft shadow, so the PNG stays fully transparent around the character
    cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 82
    cam = bpy.data.objects.new('cam', cam_data); bpy.context.collection.objects.link(cam)
    cam.location = (2.6, -7.6, 3.4)
    tgt = bpy.data.objects.new('tgt', None); bpy.context.collection.objects.link(tgt); tgt.location = (0.45, 0, 1.0)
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
