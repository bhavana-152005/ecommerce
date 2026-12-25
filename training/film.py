"""The Bellevoix dressing film, built and rendered in Blender.
blender -b --factory-startup -P film.py -- still 0,60 | frames 0 450 1 | save"""
import bpy, math, sys, os, random
import numpy as np
from mathutils import Vector, Matrix

R = os.path.dirname(os.path.abspath(__file__)); T = R + "/tex/"
args = sys.argv[sys.argv.index("--") + 1:]
FPS, STEP, N = 30, 90, 5          # five outfits, three seconds each
FRAMES = STEP * N
pi = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

def smooth(x): x = max(0, min(1, x)); return x * x * x * (x * (6 * x - 15) + 10)

# ---------- materials ----------
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
GOLD = "#d9a441"
def base(name, col, rough=.5, metal=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    for a, v in k.items(): b.inputs[a.replace("_", " ")].default_value = v
    return m
def tex(m, file, vector=None, colour=False):
    n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(T + file, check_existing=True)
    if not colour: n.image.colorspace_settings.name = "Non-Color"
    return n

def fabric(name, col, pattern=None, rough=.45, sheen=.6, metal=0, sparkle=0, gold=GOLD, tint=(1, 1, 1, 1)):
    """Cloth with gold embroidery. It appears and disappears along a glowing line that travels down the garment."""
    m = base(name, col, rough, metal); t = m.node_tree; N_, L = t.nodes, t.links; b = N_["Principled BSDF"]
    b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = .35; b.inputs["Sheen Tint"].default_value = tint
    def math_(op, a, c=None):
        n = N_.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    if pattern:
        i = tex(m, pattern); mask = i.outputs["Color"]
        for sock, x, y in (("Base Color", srgb(col), srgb(gold)), ("Metallic", metal, 1.0), ("Roughness", rough, .27)):
            mix = N_.new("ShaderNodeMix")
            if sock == "Base Color":
                mix.data_type = "RGBA"; mix.inputs[6].default_value = x; mix.inputs[7].default_value = y; L.new(mix.outputs[2], b.inputs[sock])
            else:
                mix.inputs[2].default_value = x; mix.inputs[3].default_value = y; L.new(mix.outputs[0], b.inputs[sock])
            L.new(mask, mix.inputs[0])
        bump = N_.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .25; bump.inputs["Distance"].default_value = .01
        L.new(mask, bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    if sparkle:
        v = N_.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 95
        c = N_.new("ShaderNodeTexCoord"); L.new(c.outputs["Object"], v.inputs["Vector"])
        g = N_.new("ShaderNodeBump"); g.inputs["Strength"].default_value = sparkle; g.inputs["Distance"].default_value = .012
        L.new(v.outputs["Color"], g.inputs["Height"]); L.new(g.outputs[0], b.inputs["Normal"])
    c = N_.new("ShaderNodeTexCoord"); s = N_.new("ShaderNodeSeparateXYZ"); L.new(c.outputs["Object"], s.inputs[0]); z = s.outputs["Z"]
    at = {}
    for k in ("lo", "hi"):
        a = N_.new("ShaderNodeAttribute"); a.attribute_type = "OBJECT"; a.attribute_name = k; at[k] = a.outputs["Fac"]
    L.new(math_("MULTIPLY", math_("GREATER_THAN", z, at["lo"]), math_("LESS_THAN", z, at["hi"])), b.inputs["Alpha"])
    near = math_("MINIMUM", math_("ABSOLUTE", math_("SUBTRACT", z, at["lo"])), math_("ABSOLUTE", math_("SUBTRACT", z, at["hi"])))
    L.new(math_("MULTIPLY", math_("LESS_THAN", near, .035), 9), b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = srgb("#ffce72")
    m.surface_render_method = "DITHERED"; m.use_backface_culling = False
    return m

# ---------- mesh helpers ----------
def mesh(name, v, f, mats, uv=None, idx=None, sub=0, thick=0, shade=True, seam=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.update()
    for m in mats: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set("material_index", idx)
    if uv is not None:
        lay = me.uv_layers.new()
        for p in me.polygons:
            us = [uv[me.loops[l].vertex_index] for l in p.loop_indices]
            wrap = seam and max(u[0] for u in us) - min(u[0] for u in us) > .5
            for l, u in zip(p.loop_indices, us): lay.data[l].uv = (u[0] + (1 if wrap and u[0] < .5 else 0), 1 - u[1])
    if shade: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    if thick: a = o.modifiers.new("t", "SOLIDIFY"); a.thickness = thick; a.offset = 1
    if sub: a = o.modifiers.new("s", "SUBSURF"); a.levels = a.render_levels = sub
    return o
def curve(rows, n):
    """Smooth curve through the rows (Catmull-Rom)."""
    rows = np.array(rows, float); out = []; k = len(rows) - 1
    for i in range(n + 1):
        t = i / n * k; j = min(int(t), k - 1); u = t - j
        a, b, c, d = (rows[max(0, min(k, j + q))] for q in (-1, 0, 1, 2))
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)
def loft(name, rows, mats, n=96, steps=60, pleat=None, thick=0, grow=0, cap=False, opening=None, wave=None):
    """rows: z, half width, half depth, y offset. pleat(v) -> (count, depth)."""
    q = curve(rows, steps); v, uv, f = [], [], []
    for i, (z, rx, ry, yo) in enumerate(q):
        w = i / steps; c, amp = pleat(w) if pleat else (0, 0)
        for k in range(n):
            a = 2 * pi * k / n; p = 1 + amp * (math.cos(c * a) + .35 * math.cos(c * a * .5 + 1.3)) if amp else 1
            dz = wave(a) * smooth(max(0, w - .75) * 4) if wave else 0
            top = opening(a) * (1 - w) ** 3 if opening else 0
            v.append(((rx + grow) * p * math.cos(a), yo - (ry + grow) * p * math.sin(a), z + dz + top)); uv.append((k / n, w))
    for i in range(steps):
        for k in range(n): f.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if cap: f += [tuple(range(n - 1, -1, -1)), tuple(steps * n + k for k in range(n))]
    return mesh(name, v, f, mats, uv, thick=thick)
def tube(name, pts, rad, mat, n=14, steps=36, flat=1):
    q = curve([(*p, r) for p, r in zip(pts, rad)], steps); v, uv, f = [], [], []; side = None
    for i in range(steps + 1):
        d = Vector(q[min(steps, i + 1)][:3] - q[max(0, i - 1)][:3]).normalized()
        side = (side - d * side.dot(d)).normalized() if side else d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized()
        up = d.cross(side)
        for k in range(n):
            a = 2 * pi * k / n; v.append(Vector(q[i][:3]) + (side * math.cos(a) + up * math.sin(a) * flat) * q[i][3]); uv.append((k / n, i / steps))
    for i in range(steps):
        for k in range(n): f.append((i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n))
    f += [tuple(range(n)), tuple(steps * n + k for k in range(n - 1, -1, -1))]
    return mesh(name, v, f, [mat], uv)
def ball(name, at, size, mat, rot=(0, 0, 0)):
    n, k = 32, 20; v, f, uv = [], [], []
    for i in range(k + 1):
        for j in range(n):
            a, b = pi * i / k, 2 * pi * j / n; v.append((size[0] * math.sin(a) * math.cos(b), size[1] * math.sin(a) * math.sin(b), size[2] * math.cos(a))); uv.append((j / n, i / k))
    for i in range(k):
        for j in range(n): f.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
    o = mesh(name, v, f, [mat], uv); o.location = at; o.rotation_euler = rot; return o
def join(name, obs):
    dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update(); dg.update()
    for o in obs:                      # bake modifiers and transforms
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); o.modifiers.clear(); o.data = me; o.matrix_world = Matrix()
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs, object=obs[0]): bpy.ops.object.join()
    obs[0].name = name; return obs[0]

# ---------- the character: a couture sketch come to life ----------
skin = base("skin", "#a86a48", .42, Subsurface_Weight=.12, Subsurface_Scale=.05, Coat_Weight=.15)
skin.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (.6, .25, .15)
hair = base("hair", "#150b12", .3, Coat_Weight=.4); lip = base("lip", "#a5122a", .3, Coat_Weight=.5); ink = base("ink", "#140a10", .5)
gold = base("gold", GOLD, .22, 1); ruby = base("ruby", "#8a0a24", .1, .3, Coat_Weight=1)
TORSO = [(2.86, .078, .078, .03), (2.74, .076, .078, .02), (2.66, .105, .092, .012), (2.61, .19, .105, .005), (2.55, .272, .12, 0), (2.44, .292, .145, -.005), (2.30, .275, .178, -.022),
         (2.18, .235, .158, -.012), (2.02, .182, .13, 0), (1.92, .19, .137, .004), (1.78, .262, .178, .012), (1.64, .29, .2, .015), (1.5, .27, .19, .01), (1.38, .2, .16, 0)]
def at_body(z):
    r = TORSO[::-1]; c = curve(r, 120); zs = c[:, 0]; return [float(np.interp(z, zs, c[:, i])) for i in (1, 2, 3)]
def around(a, z, off=0):
    rx, ry, yo = at_body(z); return Vector(((rx + off) * math.cos(a), yo - (ry + off) * math.sin(a), z))
HEAD = Vector((0, -.005, 3.015))
def head():
    n, k = 64, 48; v, f, uv = [], [], []
    for i in range(k + 1):
        for j in range(n):
            a, b = pi * i / k, 2 * pi * j / n; x, y, z = math.sin(a) * math.cos(b), -math.sin(a) * math.sin(b), math.cos(a)
            low = smooth(-z * .9 + .1); wx = .188 * (1 - .27 * low ** 1.3); wy = .2 * (1 - .2 * low); p = Vector((x * wx, y * wy, z * (.225 if z > 0 else .243)))
            if y < 0:                      # a gentle nose, cheeks and chin
                g = lambda cx, cz, sx, sz: math.exp(-((p.x - cx) / sx) ** 2 - ((p.z - cz) / sz) ** 2)
                p.y -= .034 * g(0, -.055, .02, .03) + .014 * g(0, .0, .017, .06) + .010 * g(0, -.205, .04, .03) + .009 * (g(.085, -.06, .05, .05) + g(-.085, -.06, .05, .05)) - .012 * (g(.065, .022, .036, .022) + g(-.065, .022, .036, .022)) + .008 * g(0, -.128, .034, .018)
            v.append(p + HEAD); uv.append((j / n, i / k))
    for i in range(k):
        for j in range(n): f.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    return mesh("head", v, f, [skin], uv)
body = [head(), loft("torso", TORSO, [skin], cap=True)]
bpy.context.view_layer.update()
def face(x, z, out=.0):
    ok, p, nrm, _ = body[0].ray_cast(Vector((x, -1, HEAD.z + z)), Vector((0, 1, 0))); return p + Vector((0, -out, 0))
def stroke(pts, w, mat, name="line"):
    P = [face(x, z, .002) for x, z in pts]; return tube(name, P, [w * math.sin(pi * (i + .35) / (len(P) - .3)) + .0012 for i in range(len(P))], mat, 8, 24)
for s in (-1, 1):
    body.append(stroke([(s * .030, .008), (s * .047, -.008), (s * .072, -.014), (s * .098, -.005), (s * .126, .02)], .0062, ink))         # closed, smiling eye with a wing
    for q in range(5): x = .052 + q * .0145; body.append(stroke([(s * x, -.012 + .0016 * q), (s * (x + .005), -.024 + .0024 * q), (s * (x + .012), -.030 + .0040 * q)], .0021, ink))
    body.append(stroke([(s * .028, .060), (s * .060, .076), (s * .094, .075), (s * .126, .054)], .0062, hair))
    a = around(0, 2.5); ear = ball("ear", (s * .182, .012, HEAD.z - .035), (.02, .036, .05), skin); body.append(ear)
    x = s * .192; body += [ball("stud", (x, -.012, HEAD.z - .088), (.018, .014, .018), ruby), ball("bell", (x, -.012, HEAD.z - .135), (.032, .032, .026), gold)]
    for q in range(8): b = 2 * pi * q / 8; body.append(ball("drop", (x + .028 * math.cos(b), -.012 + .028 * math.sin(b), HEAD.z - .168), (.007, .007, .012), gold))
upper = mesh("lipU", *[(lambda P: ([p for p in P], [(i, i + 1, i + 9, i + 8) for i in range(7)]))([face(-.042 + .012 * i, -.120 + .009 * math.sin(pi * i / 7) - (.004 if i in (3, 4) else 0), .006) for i in range(8)] + [face(-.042 + .012 * i, -.1285 - .002 * math.sin(pi * i / 7), .009) for i in range(8)])][0], [lip], sub=2)
lower = mesh("lipL", *[(lambda P: ([p for p in P], [(i, i + 1, i + 9, i + 8) for i in range(7)]))([face(-.042 + .012 * i, -.1285 - .002 * math.sin(pi * i / 7), .009) for i in range(8)] + [face(-.040 + .0114 * i, -.129 - .017 * math.sin(pi * i / 7), .006) for i in range(8)])][0], [lip], sub=2)
body += [upper, lower, ball("bindi", face(0, .072, .001), (.0095, .005, .0095), ruby)]
# hair: a sleek centre parting and a low bun with gold
def cap():
    n, k = 72, 30; v, f, uv = [], [], []
    for i in range(k + 1):
        for j in range(n):
            b = 2 * pi * j / n; fr = max(0, math.sin(b)); a = pi * (.72 - .42 * fr ** .6) * i / k; rr = 1.07 - .02 * math.exp(-(math.cos(b) * math.sin(a) / .05) ** 2) * fr
            v.append(HEAD + Vector((.19 * rr * math.sin(a) * math.cos(b), -.2 * rr * math.sin(a) * math.sin(b), .232 * rr * math.cos(a)))); uv.append((j / n, i / k))
    for i in range(k):
        for j in range(n): f.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    return mesh("hair", v, f, [hair], uv, thick=.012)
body.append(cap())
def on_head(x, z, out):                    # a point just above the head, seen from the front
    y = -.2 * math.sqrt(max(0.0, 1 - (x / .19) ** 2 - (z / .232) ** 2)); return HEAD + Vector((x, y, z)) * (1 + out)
for s in (-1, 1):                          # deep 1930s waves, swept from the parting to behind the ear
    for q in range(6):
        u = q / 5; pts = [on_head(s * x, z, .07) for x, z in ((.012 + .002 * q, .212 - .012 * q), (.062, .196 - .024 * u - .010), (.112, .160 - .034 * u), (.150, .105 - .03 * u), (.170, .045 - .02 * u))] + [HEAD + Vector((s * .200, -.02 + .05 * (1 - u), -.015)), HEAD + Vector((s * .170, .10, -.05 - .03 * u))]
        body.append(tube("wave", pts, [.010, .024, .028, .027, .025, .022, .012], hair, 12, 40, .8))
for q in range(9):                         # a high twisted bun
    a = 2 * pi * q / 9; c0 = HEAD + Vector((0, .055, .27)); body.append(tube("twist", [c0 + Vector((.10 * math.cos(a + w * 1.9) * r, .10 * math.sin(a + w * 1.9) * r, h)) for w, r, h in ((0, .95, -.055), (.3, 1.18, -.01), (.6, 1.15, .045), (.85, .75, .09), (1, .15, .108))], [.03, .043, .043, .036, .02], hair, 12, 30))
for q in range(18): a = 2 * pi * q / 18; body.append(ball("bunpin", HEAD + Vector((.128 * math.cos(a), .055 + .118 * math.sin(a), .222)), (.0135,) * 3, gold if q % 3 else ruby))
body.append(tube("tikka", [face(0, z, .008) + Vector((0, 0, 0)) for z in (.122, .145, .168)] + [HEAD + Vector((0, -.135, .206)), HEAD + Vector((0, -.05, .245))], [.004] * 5, gold, 8))
body.append(ball("tikkadrop", face(0, .112, .008), (.017, .008, .021), gold))
# arms: one hand on the hip, the other raised
def hand(at, d, up, s):
    d, up = Vector(d).normalized(), Vector(up); up = (up - d * up.dot(d)).normalized(); w = d.cross(up); at = Vector(at); out = []
    out.append(tube("palm", [at, at + d * .05, at + d * .10], [.03, .041, .034], skin, 14, 14, .5))
    for i, (o, l, c) in enumerate(((-.028, .10, .03), (-.0095, .115, .02), (.0095, .11, .025), (.027, .088, .045))):
        p = at + d * .092 + w * o * s; out.append(tube("finger", [p, p + d * l * .5 + up * c * .25, p + d * l + up * c], [.0122, .0108, .0065], skin, 10, 12))
        out.append(ball("nail", p + d * (l + .002) + up * c, (.0068, .0068, .0095), lip))
    p = at + d * .02 - w * .03 * s; out.append(tube("thumb", [p, p + d * .045 - w * .034 * s, p + d * .09 - w * .036 * s], [.014, .012, .007], skin, 10, 12)); return out
A = [((.20, 0, 2.535), .058), ((.33, .008, 2.495), .068), ((.50, .05, 2.28), .05), ((.585, .07, 2.08), .043), ((.50, .0, 1.96), .042), ((.405, -.075, 1.88), .03), ((.375, -.10, 1.855), .027)]
B = [((-.20, 0, 2.535), .058), ((-.33, -.004, 2.50), .068), ((-.53, -.02, 2.34), .05), ((-.655, -.05, 2.25), .043), ((-.72, -.10, 2.42), .042), ((-.755, -.13, 2.60), .03), ((-.76, -.135, 2.65), .027)]
for P in (A, B): body.append(tube("arm", [p for p, r in P], [r for p, r in P], skin, 20, 60))
body += hand(A[-1][0], (-.45, -.12, -.72), (0, -1, .1), 1) + hand(B[-1][0], (-.12, -.12, 1), (-.8, -.4, 0), -1)
def bangles(P, i, n, g):
    p, q = Vector(P[-1][0]), Vector(P[-2][0]); d = (q - p).normalized()
    for k in range(n):
        bpy.ops.mesh.primitive_torus_add(major_radius=.036 + .0008 * k, minor_radius=.0052, major_segments=32, minor_segments=8, location=p + d * (.012 + k * g)); o = bpy.context.object
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.data.materials.append(gold if k % 3 else ruby); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); body.append(o)
bangles(A, 0, 6, .0125); bangles(B, 0, 6, .0125)
for k in range(33):                       # a collar of gold drops
    a = pi * (.02 + .96 * k / 32); p = around(a, 2.615 - .05 * math.sin(a) ** 2, .012); body.append(ball("bead", p, (.011, .011, .011), gold))
    if k % 2 == 0: body.append(ball("drop", p + (around(a, 2.57 - .06 * math.sin(a) ** 2, .014) - p) * 1.0, (.012, .010, .02), ruby if k % 4 == 0 else gold))
for s in (-1, 1):                          # legs and heels
    body.append(tube("leg", [(s * .115, .01, 1.5), (s * .115, 0, 1.25), (s * .10, -.01, .9), (s * .10, .02, .62), (s * .092, .02, .3), (s * .09, .01, .16)], [.135, .118, .075, .07, .045, .034], skin, 20))
    body.append(tube("shoe", [(s * .09, .04, .15), (s * .09, -.03, .11), (s * .095, -.12, .045), (s * .095, -.2, .03)], [.036, .038, .042, .012], gold, 14)); body.append(tube("heel", [(s * .09, .045, .13), (s * .09, .05, .0)], [.016, .006], gold, 10, 6))
flesh = [o for o in body if o.data.materials[0] == skin]; rest = [o for o in body if o.data.materials[0] != skin]
flesh = join("skin", flesh); a = flesh.modifiers.new("melt", "REMESH"); a.mode = "VOXEL"; a.voxel_size = .0065; a.use_smooth_shade = True
a = flesh.modifiers.new("soft", "SMOOTH"); a.factor = .5; a.iterations = 7
lady = join("Lady", [flesh] + rest)

# ---------- outfits (all in the character's own space, feet at 0) ----------
def bodice(name, mat, top, bottom=1.93, off=.012, opening=None, n=96):
    return loft(name, [(z, *[x + (off if i < 2 else 0) for i, x in enumerate(at_body(z))]) for z in np.linspace(top, bottom, 9)], [mat], n, 40, thick=.006, opening=opening)
def straps(mat, r=.007, zt=2.42):
    o = []
    for s in (-1, 1): o.append(tube("strap", [around(pi / 2 - s * .72, zt, .015), around(pi / 2 - s * .78, 2.52, .012), Vector((s * .205, .0, 2.622)), around(-pi / 2 + s * .75, 2.52, .012), around(-pi / 2 + s * .7, zt, .013)], [r] * 5, mat, 8))
    return o
def sleeves(mat, end, grow=.012):
    o = []
    for P in (A, B):
        c = curve([(*p, r) for p, r in P], 40)[1:max(4, int(40 * end))]; o.append(tube("sleeve", [tuple(x[:3]) for x in c[::2]], [x[3] + grow for x in c[::2]], mat, 24, 40))
    return o
def ribbon(name, path, mat, folds=5, depth=.018, nu=140, nv=28):
    """path: (point, direction across, width, outward)."""
    q = curve([(*p, *w, k, *o) for p, w, k, o in path], nu); v, uv, f = [], [], []
    for i, r in enumerate(q):
        p, w, k, o = Vector(r[:3]), Vector(r[3:6]).normalized(), r[6], Vector(r[7:10]).normalized()
        for j in range(nv + 1):
            t = j / nv - .5; v.append(p + w * k * t + o * depth * (math.cos(folds * 2 * pi * t) + .3 * math.sin(i * .11 + t * 5))); uv.append((i / nu, j / nv))
    for i in range(nu):
        for j in range(nv): f.append((i * (nv + 1) + j, i * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j))
    return mesh(name, v, f, [mat], uv, thick=.004)
up_ = Vector((0, 0, 1))
def wrap(a, z, off, k, tilt=.0):
    p = around(a, z, off); o = Vector((math.cos(a), -math.sin(a), 0)); side = Vector((math.sin(a), math.cos(a), 0)); return (tuple(p), tuple((up_ + side * tilt).normalized()), k, tuple(o))
sweet = lambda a: .05 * abs(math.cos(a)) * max(0, math.sin(a)) - .03 * max(0, -math.sin(a)) - .035 * math.exp(-((a - pi / 2) / .16) ** 2)

velvet = fabric("velvet", "#0d0a10", "gown.png", .5, .5); silkgold = fabric("silkgold", "#b9802f", None, .26, .3, .75)
red = fabric("red", "#8f0617", "lehenga.png", .33, .06); redb = fabric("redb", "#8f0617", "blouse.png", .33, .06); redr = fabric("redr", "#a81230", "ribbon.png", .36, .06)
green = fabric("green", "#0b5f49", "saree.png", .3, .08); greenb = fabric("greenb", "#5a1636", "blouse.png", .36, .08); greenr = fabric("greenr", "#0b5f49", "ribbon.png", .3, .08)
silver = fabric("silver", "#c3c8d6", None, .2, .1, .95, sparkle=.55); ivory = fabric("ivory", "#f1e4cf", "anarkali.png", .45, .6); ivoryr = fabric("ivoryr", "#c4607a", "ribbon.png", .4, .12)

def gown():
    main = loft("g", [(2.40, *[x + d for x, d in zip(at_body(2.40), (.014, .016, 0))]), (2.28, .293, .200, -.022), (2.02, .198, .146, 0), (1.80, .272, .188, .01), (1.62, .304, .214, .015), (1.3, .268, .2, .01), (.95, .205, .18, 0), (.6, .27, .27, .02), (.28, .45, .48, .06), (.02, .66, .74, .12)], [velvet], 144, 90, lambda w: (14, .05 * smooth((w - .55) * 2.4)), .006, opening=sweet)
    # the golden overskirt opens at the front
    n, k = 150, 60; v, uv, f = [], [], []; prof = curve([(1.965, .205, .152, 0), (1.80, .33, .25, .02), (1.4, .50, .43, .07), (.8, .72, .70, .16), (.02, .98, 1.12, .33)], k)
    for i, (z, rx, ry, yo) in enumerate(prof):
        w = i / k; half = pi * (.30 + .10 * w)
        for j in range(n + 1):
            t = j / n; a = pi / 2 + half + (2 * pi - 2 * half) * t; p = 1 + (.012 + .05 * w) * math.cos(34 * a) * smooth(w * 5)
            v.append((rx * p * math.cos(a), yo - ry * p * math.sin(a), z)); uv.append((t, w))
    for i in range(k):
        for j in range(n): f.append((i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j))
    belt = loft("belt", [(1.995, .2, .148, 0), (1.965, .212, .158, 0), (1.93, .212, .16, .003)], [silkgold], 96, 10, thick=.006)
    return join("Signature Gown", [main, mesh("over", v, f, [silkgold], uv, thick=.005), belt])
def flare(mats, name, rows, c, d0, d1, thick=.006):
    return loft(name, rows, mats, 260, 80, lambda w: (c, d0 + (d1 - d0) * w), thick)
def lehenga():
    s = flare([red], "sk", [(1.90, .208, .152, .003), (1.78, .30, .22, .01), (1.5, .43, .36, .02), (1.0, .64, .58, .04), (.45, .83, .78, .05), (.02, .95, .9, .06)], 26, .012, .042)
    d = ribbon("dup", [wrap(1.9 * pi, 1.9, .05, .10), wrap(2.2 * pi, 1.95, .05, .14, -.6), wrap(2.42 * pi, 2.18, .045, .17, -.9), wrap(2.62 * pi, 2.42, .035, .18, -1.0), ((-.215, .0, 2.65), (1, .1, .1), .17, (0, 0, 1)), ((-.23, .16, 2.5), (1, 0, .1), .22, (0, 1, 0)), ((-.27, .30, 2.05), (1, 0, 0), .32, (0, 1, 0)), ((-.36, .52, 1.3), (1, 0, 0), .42, (0, 1, 0)), ((-.42, .78, .5), (1, 0, 0), .46, (0, 1, 0))], redr, 5, .014)
    return join("Crimson Lehenga", [s, bodice("ch", redb, 2.46, 2.16, .014, sweet), d] + sleeves(redb, .30) + straps(redb, .03, 2.40))
def saree():
    s = loft("sk", [(1.88, .212, .156, .003), (1.76, .285, .2, .012), (1.62, .312, .222, .015), (1.3, .30, .235, .01), (.8, .29, .27, .0), (.3, .35, .36, .0), (.02, .43, .46, .0)], [green], 300, 80, None, .006)
    for q in s.data.vertices:                 # front pleats
        a = math.atan2(-q.co.y, q.co.x); g = math.exp(-((a - pi / 2) / .42) ** 2) * smooth((1.86 - q.co.z) * 2.2); r = 1 + .06 * g * math.cos(46 * a) + .05 * g; q.co.x *= r; q.co.y *= r
    p = ribbon("pal", [wrap(1.95 * pi, 1.80, .03, .20), wrap(2.2 * pi, 1.88, .035, .24, -.35), wrap(2.42 * pi, 2.05, .036, .28, -.75), wrap(2.64 * pi, 2.33, .034, .27, -1.0), ((-.215, .0, 2.655), (1, .1, .15), .20, (0, 0, 1)), ((-.24, .17, 2.5), (1, 0, .1), .26, (0, 1, 0)), ((-.27, .27, 2.0), (1, 0, 0), .38, (0, 1, 0)), ((-.30, .36, 1.3), (1, 0, 0), .46, (0, 1, 0)), ((-.32, .42, .62), (1, 0, 0), .48, (0, 1, 0))], greenr, 6, .012)
    return join("Emerald Saree", [s, bodice("bl", greenb, 2.47, 2.15, .014, sweet), p] + sleeves(greenb, .36) + straps(greenb, .03, 2.40))
def slip():
    a = loft("s", [(2.40, .322, .172, -.008), (2.28, .291, .198, -.022), (2.02, .206, .152, 0), (1.80, .274, .19, .01), (1.62, .304, .214, .015), (1.3, .288, .215, .01), (.8, .275, .23, .0), (.3, .33, .31, .02), (.02, .42, .46, .07)], [silver], 160, 90, lambda w: (9, .055 * smooth((w - .5) * 2)), .005, opening=lambda a: sweet(a) - .06 * math.exp(-((a - pi / 2) / .5) ** 2))
    return join("Millennium Silver", [a] + straps(silver, .006))
def anarkali():
    s = flare([ivory], "sk", [(2.10, .225, .16, -.006), (2.0, .235, .175, 0), (1.7, .39, .32, .01), (1.2, .58, .52, .02), (.6, .76, .71, .03), (.14, .87, .83, .03)], 30, .006, .04)
    b = bodice("bo", ivory, 2.52, 2.06, .014); sash = loft("sash", [(2.125, .235, .172, -.008), (2.08, .243, .18, -.004), (2.04, .24, .18, 0)], [silkgold], 96, 10, thick=.006)
    d = ribbon("dup", [((.29, -.20, 1.15), (1, 0, 0), .22, (0, -1, 0)), ((.25, -.235, 1.9), (1, 0, 0), .16, (.2, -1, 0)), ((.225, -.20, 2.35), (1, 0, 0), .13, (0, -1, .2)), ((.215, .0, 2.645), (1, 0, -.2), .13, (0, 0, 1)), ((.235, .17, 2.4), (1, 0, 0), .17, (0, 1, 0)), ((.27, .36, 1.7), (1, 0, 0), .26, (0, 1, 0)), ((.33, .62, .8), (1, 0, 0), .32, (0, 1, 0))], ivoryr, 4, .012)
    return join("Ivory Anarkali", [s, b, sash, d] + sleeves(ivory, .62))
outfits = [f() for f in (gown, lehenga, slip, saree, anarkali)]

# ---------- the set ----------
CX = 1.85                                   # the character stands right of centre, the words go on the left
def lathe(name, prof, mat, n=160):
    v, f = [], []
    for r, z in prof:
        for k in range(n): a = 2 * pi * k / n; v.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(prof) - 1):
        for k in range(n): f.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    f.append(tuple(range((len(prof) - 1) * n, len(prof) * n))); o = mesh(name, v, f, [mat], shade=False); o.location = (CX, 0, 0); return o
wall = base("wall", "#3a2055", .62); floor = base("floor", "#24123a", .16, Coat_Weight=.3); stone = base("stone", "#43265f", .3, Coat_Weight=.4); dais = base("dais", "#e9dcca", .6)
lathe("step1", [(1.95, -.56), (1.95, -.24), (1.93, -.22), (0, -.22)], stone); lathe("trim1", [(1.965, -.56), (1.965, -.525), (0, -.525)], gold); lathe("trim1b", [(1.965, -.262), (1.965, -.235), (0, -.262)], gold)
lathe("step2", [(1.42, -.22), (1.42, -.03), (1.40, -.01), (0, -.01)], stone); lathe("trim2", [(1.436, -.045), (1.436, -.015), (0, -.045)], gold); lathe("top", [(1.36, -.012), (1.36, 0), (0, 0)], dais)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.56)); bpy.context.object.data.materials.append(floor)
v, f = [], []; n = 900                      # fluted velvet wall, gently curved
for i in range(n + 1):
    x = -14 + 28 * i / n; y = 3.3 - .018 * x * x + .09 * abs(math.sin(x * 5.2)); v += [(x, y, -.56), (x, y, 9)]
f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]; mesh("wall", v, f, [wall])
def torus(r, t, loc, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, major_segments=200, minor_segments=16, location=loc, rotation=(pi / 2, 0, 0)); o = bpy.context.object; o.data.materials.append(mat); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); return o
HZ = 2.55
# her halo is a gold record, turning slowly
torus(1.92, .03, (CX, 2.72, HZ), gold)
rec = base("record", "#c98a2a", .2, 1); nt = rec.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.rings_direction = "Z"; wv.inputs["Scale"].default_value = 9
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .22; bp.inputs["Distance"].default_value = .02
nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Color"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"]); nt.nodes["Principled BSDF"].inputs["Anisotropic"].default_value = .8
bpy.ops.mesh.primitive_circle_add(vertices=200, radius=1.92, fill_type="NGON", location=(CX, 2.74, HZ), rotation=(pi / 2, 0, 0)); record = bpy.context.object; record.data.materials.append(rec)
label = base("label", "#2c1545", .45); bpy.ops.mesh.primitive_circle_add(vertices=160, radius=1.16, fill_type="NGON", location=(CX, 2.70, HZ), rotation=(pi / 2, 0, 0)); bpy.context.object.data.materials.append(label)
torus(1.16, .014, (CX, 2.69, HZ), gold)
def lotus(at, size, turn):
    pink = base("lotus" + str(turn), "#d8356f", .42, Subsurface_Weight=.25, Subsurface_Scale=.05, Sheen_Weight=.4); nt = pink.node_tree; uvn = nt.nodes.new("ShaderNodeUVMap"); se = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = srgb("#f6c9a0"); r.color_ramp.elements[1].color = srgb("#c2185b"); r.color_ramp.elements[0].position = .05; r.color_ramp.elements[1].position = .85
    nt.links.new(uvn.outputs[0], se.inputs[0]); nt.links.new(se.outputs["Y"], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    v, f, uv = [], [], []
    for ring_, (count, lean, long) in enumerate(((6, .25, .82), (9, .62, .98), (11, 1.02, 1.05), (12, 1.35, 1.0))):
        for q in range(count):
            a = 2 * pi * (q + .5 * (ring_ % 2)) / count + turn; s = len(v)
            for i in range(15):
                u = i / 14; bend = lean * (1.15 - .35 * u); r_ = .10 + long * u * math.sin(bend); z = long * u * math.cos(bend) + .10 * u * u
                w = .235 * long * math.sin(pi * min(1, u ** .8 * .97 + .03)) ** .75
                for j in range(9):
                    k = j / 4 - 1; rr = r_ - .10 * k * k * (1 if u < .95 else 0); v.append((rr * math.cos(a) - w * k * math.sin(a), rr * math.sin(a) + w * k * math.cos(a), z + .07 * k * k)); uv.append((j / 8 * .4, 1 - u))
            for i in range(14):
                for j in range(8): f.append((s + i * 9 + j, s + i * 9 + j + 1, s + i * 9 + j + 10, s + i * 9 + j + 9))
    o = mesh("lotus", v, f, [pink], uv, thick=.012); o.location = at; o.scale = (size,) * 3; o.rotation_euler = (.32, 0, 0)
    c_ = ball("heart", Vector(at) + Vector((0, -.03, .16)) * size, (.17 * size, .17 * size, .2 * size), gold)
lotus((CX - 2.42, -.35, -.50), .74, .2); lotus((CX + 2.35, .1, -.50), .92, .5); lotus((CX - 2.95, .55, -.52), .50, .9); lotus((CX + 2.0, -1.55, -.52), .48, .1)
def decal(file, w, loc, glow=.0):
    """The logo artwork, laid on as brushed gold."""
    img = bpy.data.images.load(T + file, check_existing=True); h = w * img.size[1] / img.size[0]
    m = base("brand" + file + str(w), "#e2b45a", .28, 1); n = 32
    o = mesh("brand", [(w * (k / n - .5), 0, h * s) for s in (-.5, .5) for k in range(n + 1)], [(k, k + 1, k + n + 2, k + n + 1) for k in range(n)], [m], [(k / n, 1 - s) for s in (0, 1) for k in range(n + 1)], shade=False, seam=False); o.location = loc
    i = m.node_tree.nodes.new("ShaderNodeTexImage"); i.image = img; m.node_tree.links.new(i.outputs["Alpha"], m.node_tree.nodes["Principled BSDF"].inputs["Alpha"])
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = srgb("#d9a441"); b.inputs["Emission Strength"].default_value = glow; m.surface_render_method = "DITHERED"; return o
decal("crest.png", 1.95, (CX, 2.66, HZ + .03), .35)
word = decal("word.png", 1.45, (CX, -1.985, -.385), .9)
for q in word.data.vertices: q.co.y = 1.985 - math.sqrt(max(0, 1.985 ** 2 - q.co.x ** 2))
# sweeping line of gold, and dust in the air
line = torus(.6, .006, (0, 0, 0), None or base("line", "#ffd98a", .3, 0, Emission_Strength=14)); line.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = srgb("#ffcf7a"); line.rotation_euler = (.10, 0, 0)
random.seed(5); dustm = base("dust", GOLD, .25, 1, Emission_Strength=.6); dustm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = srgb("#ffce72"); dust = []
bpy.ops.mesh.primitive_plane_add(size=1); pm = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); pm.materials.append(dustm)
for i in range(170):
    o = bpy.data.objects.new("petal", pm); S.collection.objects.link(o); dust.append((o, random.uniform(-4.4, 4.8), random.uniform(-2.2, 2.3), random.random(), random.choice((1, 1, 2)), random.random() * 6.28, random.uniform(.012, .034), random.choice((-2, -1, 1, 2, 3))))
# butterflies of the Bellevoix finale are left to the page; here the light does the work
def area(loc, to, size, power, col="#ffffff"):
    l = bpy.data.lights.new("a", "AREA"); l.shape = "DISK"; l.size = size; l.energy = power; l.color = srgb(col)[:3]; o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
c = (CX, 0, 1.8)
area((CX - 3.2, -5, 4.8), c, 2.6, 520, "#fff1dc"); area((CX + 4, -3.6, 3), c, 2.2, 170, "#cdb6ff"); area((CX - 2.6, 2.1, 4.8), (CX, 0, 2), 1.2, 330, "#ffd9a0"); area((CX + 2.8, 2.0, 4.6), (CX, 0, 2), 1.2, 330, "#e6c8ff")
area((CX, .6, 6.2), (CX, 2.7, 2.2), 1.5, 190, "#ffdca6"); area((-3.5, -1, 6), (-3.5, 3.2, 1.5), 2.5, 120, "#b98cff"); area((CX, -6, .2), (CX, 0, .8), 3, 60, "#ffe6c8")
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = srgb("#5b3b7d"); W.node_tree.nodes["Background"].inputs[1].default_value = .35
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 58; cam.data.sensor_width = 36
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 1.6

# ---------- animation ----------
me = Vector((CX, 0, 0)); pivot = bpy.data.objects.new("pivot", None); S.collection.objects.link(pivot); pivot.location = me; lady.parent = pivot
worn, ring = [], []
for o in outfits:
    o.parent = pivot; worn.append(o); c2 = o.copy(); c2.parent = None; c2.name = o.name + " (circling)"; S.collection.objects.link(c2); ring.append(c2)
RX, RY, SIZE = 1.78, 1.25, .48
def pose(fr):
    fr %= FRAMES; k, x = divmod(fr, STEP); x /= STEP; t = fr / FRAMES
    d = max(0, min(1, (x - .06) / .40)); d = d * d * (3 - 2 * d); turn = smooth((x - .42) / .58)
    # she turns once while the outfits travel a quarter of the circle
    pivot.rotation_euler = (0, 0, math.radians(-14) + 2 * pi * smooth((x - .44) / .54) + .05 * math.sin(4 * pi * t)); pivot.location = me + Vector((0, 0, .008 * math.sin(10 * pi * t)))
    a, b = k, (k + 1) % N; zc = 2.78 - 2.95 * d; swapping = 0 < d < 1
    def show(o, lo, hi): o["lo"], o["hi"] = float(lo), float(hi); o.hide_render = o.hide_viewport = hi <= lo
    for i, o in enumerate(worn):
        if d >= 1: show(o, *((-9, 9) if i == b else (9, -9)))
        elif d <= 0: show(o, *((-9, 9) if i == a else (9, -9)))
        else: show(o, *((zc, 9) if i == b else (-9, zc) if i == a else (9, -9)))
    slots = [(s + 1) for s in range(4)]; slots = [i % N for i in slots]
    for j in range(k): slots[j % 4] = j         # what each place on the circle holds at the start of this step
    spots = {i: [] for i in range(N)}
    for s, i in enumerate(slots):
        ang = math.radians(90 * s - 45 - 90 * (k + turn))
        spots[i].append((ang, s))
    s0 = k % 4; leaving = slots[s0]; assert leaving == b, (k, slots)
    for i, o in enumerate(ring):
        place = next((an for an, s in spots[i] if True), None)
        if i == a: place = spots[b][0][0]
        if place is None: show(o, 9, -9); continue
        if i == b: show(o, *((-9, 9) if d <= 0 else (-9, zc) if swapping else (9, -9)))
        elif i == a: show(o, *((9, -9) if d <= 0 else (zc, 9) if swapping else (-9, 9)))
        else: show(o, -9, 9)
        fx, fy = math.sin(place), -math.cos(place)
        o.location = me + Vector((RX * fx * (1 + .10 * fy), RY * fy, 1.20 + .92 * fy + .035 * math.sin(6 * pi * t + i * 1.3))); o.scale = (SIZE,) * 3
        o.rotation_euler = (0, 0, .28 * math.sin(4 * pi * t + i) - .25 * fx)
    line.hide_render = not swapping
    if swapping:
        rr = 1.3 if False else float(np.interp(zc, [0, .5, 1.2, 1.9, 2.5, 2.8], [1.12, .98, .74, .42, .5, .4])); line.location = me + Vector((0, 0, zc)); line.scale = (rr / .6, rr / .6, 1)
    for o, x0, y0, p, v, q, s, sp in dust:
        u = (p + v * t) % 1; o.location = (x0 + .25 * math.sin(2 * pi * u + q), y0, 4.6 - 5 * u); o.scale = (s, s * .6, s); o.rotation_euler = (q + 2 * pi * sp * t, q * 2 + 2 * pi * sp * t, q)
    record.rotation_euler = (pi / 2, 2 * pi * t, 0); cam.location = (.10 * math.sin(2 * pi * t), -13.3 + .22 * math.cos(2 * pi * t), 1.86); cam.rotation_euler = (Vector((-.10, 0, 1.40)) - Vector((0, -13.3, 1.86))).to_track_quat("-Z", "Y").to_euler(); cam.data.dof.focus_distance = 13.1
    bpy.context.view_layer.update()

S.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [i.identifier for i in S.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1440, 810, 100
E = S.eevee; E.taa_render_samples = int(os.environ.get('SAMPLES', 12)); E.use_raytracing = True; E.ray_tracing_options.resolution_scale = "4"
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .25
S.render.image_settings.file_format = "PNG"; S.render.image_settings.compression = 20; S.render.fps = FPS; S.frame_end = FRAMES - 1
def shot(fr, path): pose(fr); S.render.filepath = path; bpy.ops.render.render(write_still=True)
import time
if args[0] == "still":
    for fr in map(int, args[1].split(",")): t0 = time.time(); shot(fr, f"{R}/still_{fr:03}.png"); print("STILL", fr, round(time.time() - t0, 1))
if args[0] == "frames":
    for fr in range(int(args[1]), int(args[2]), int(args[3])):
        p = f"{R}/frames/{fr:04}.png"
        if not os.path.exists(p): t0 = time.time(); shot(fr, p); print("FRAME", fr, round(time.time() - t0, 1), flush=True)
if args[0] == "save": pose(0); bpy.ops.wm.save_as_mainfile(filepath=R + "/bellevoix_film.blend")
