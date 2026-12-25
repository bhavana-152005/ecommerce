"""The film's own set, seen wider and dressed with flowers and props: the still backdrop the opening film sits in.
The film covers the middle 1440 x 810 of this 2400 x 1600 picture, from the same camera.
blender -b --factory-startup -P backdrop.py -- out.png percent samples | folder percent samples first:last:step"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); out, pct, smp, MODE = (sys.argv[sys.argv.index("--") + 1:] + ["plate"])[:4]
os.environ["SAMPLES"] = smp; sys.argv = sys.argv[:sys.argv.index("--") + 1] + ["none"]
__file__ = os.path.join(HERE, "film.py"); exec(open(__file__, encoding="utf-8-sig").read())
pose(0)
for o, *_ in dust: o.hide_render = True
line.hide_render = True; random.seed(12)
cam.location = (0, -13.3, 1.86); cam.data.sensor_width = 36 * 2400 / 1440; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 2400, 1600, int(pct)

pearl = base("pearl", "#f7eadf", .16, Coat_Weight=1, Sheen_Weight=.4); silver = base("silver", "#dfe3f0", .07, 1); blush = base("blush", "#f3b7cc", .45, Subsurface_Weight=.2, Sheen_Weight=.5); wax = base("wax", "#f6e6d2", .4, Subsurface_Weight=.4)
flame = base("flame", "#ffd08a", .4, 0, Emission_Strength=9); flame.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = srgb("#ffb65c")
def pick(name): return [o for o in S.objects if o.name.startswith(name)]
def copy(o, at, size, rot, mat=None):
    c = o.copy(); S.collection.objects.link(c); c.location = at; c.scale = (size,) * 3; c.rotation_euler = rot
    if mat: c.data = blooms[mat.name] if mat.name in blooms else blooms.setdefault(mat.name, o.data.copy()); c.data.materials.clear(); c.data.materials.append(mat)
    return c
blooms = {}; first = pick("lotus")[0]
# lotus clusters on the floor, either side and in front
for x, y, s, t in ((-5.75, -.1, .98, .3), (-4.95, -1.9, .50, .8), (-6.9, .9, .80, 1.2), (-6.35, -2.0, .62, .1), (5.35, -.5, .72, .7), (6.35, .5, 1.0, .2), (5.55, -2.2, .56, 1.1), (6.9, -1.3, .66, .4), (.35, -3.3, .52, .2), (3.35, -3.5, .60, .9), (1.9, -4.7, .42, .5), (-1.6, -3.4, .44, 1.0), (-3.4, -3.2, .56, .6)): lotus((x, y, -.50), s, t)
for x, y, s in ((-5.05, .5, .42), (-6.2, .2, .36), (5.0, .8, .44), (5.95, -1.4, .34), (2.7, -4.3, .30), (.9, -4.2, .26)): copy(first, (x, y, -.46), s, (.35, 0, x), blush)
# loose pearls
for cx, cy, n in ((-5.3, -1.2, 16), (5.5, -1.5, 16), (1.9, -3.7, 12), (-2.6, -3.0, 6)):
    for _ in range(n): r = random.uniform(.035, .10); ball("pearl", (cx + random.gauss(0, .55), cy + random.gauss(0, .4), -.56 + r), (r,) * 3, pearl)
# garlands of blossom and pearls, hung from above
def clear(gone, make, *how):  # the headline sits upper left, so what would hang behind it is made (the rest stays as it was) but not shown
    had = set(S.objects); make(*how)
    for o in set(S.objects) - had if gone else (): o.hide_render = True
def strand(x, y, low, flowers):
    z = 7.2; k = 0
    while z > low:
        ball("bead", (x, y, z), (.030,) * 3, pearl if k % 3 else gold); z -= .085; k += 1
    for i in range(flowers):
        zz = low + i * .62 * (1 + .1 * i) + .05; copy(first, (x, y - .05, zz), .20 - .012 * i, (1.15, random.uniform(-.3, .3), random.random() * 6), blush if i % 2 else None)
    tube("drop", [Vector((x, y, low)), Vector((x, y, low - .12)), Vector((x, y, low - .22))], [.006] * 3, gold); ball("drop", (x, y, low - .28), (.055, .055, .075), pearl)
for x, low, f in ((-7.0, 2.3, 5), (-6.45, 3.2, 4), (-5.95, 2.75, 5), (-5.0, 3.55, 4), (-4.55, 4.35, 3), (4.75, 4.30, 3), (5.15, 3.45, 4), (6.05, 2.85, 5), (6.55, 3.35, 4), (7.05, 2.35, 5)): clear(x < 0, strand, x, .55, low, f)
for x, low in ((-3.4, 4.95), (-2.3, 5.25), (-1.2, 5.45), (-.1, 5.2), (.75, 4.75), (1.35, 5.15), (2.35, 5.15), (2.95, 4.75), (3.75, 4.55)): clear(x < -.5, strand, x, .55, low, 3)
# mirror balls
def mirrorball(at, r):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=34, ring_count=18, radius=r, location=at); o = bpy.context.object; o.data.materials.append(silver); o.rotation_euler = (.15, .1, .4)
    for v in o.data.vertices: v.co *= 1 + random.uniform(-.006, .006)
    e = o.modifiers.new("e", "WIREFRAME"); e.use_replace = False; e.thickness = r * .012; e.offset = 0
    tube("wire", [Vector(at) + Vector((0, 0, r)), Vector(at) + Vector((0, 0, r + 2)), Vector((at[0], at[1], 8))], [.008] * 3, gold); ball("capb", (at[0], at[1], at[2] + r), (.06, .06, .05), gold)
clear(True, mirrorball, (-5.45, .1, 2.45), .50); clear(True, mirrorball, (-6.75, -.4, 3.75), .30); mirrorball((5.6, .1, 2.75), .44); mirrorball((6.75, -.3, 1.85), .28); mirrorball((1.85, .1, 5.35), .34)
# tall candles
for x, y, h in ((-6.45, 1.5, 1.15), (-5.95, 1.8, .80), (-5.45, 1.6, .55), (5.35, 1.7, .95), (5.85, 1.9, 1.40), (6.4, 1.5, 1.85)):
    b = -.56; ball("foot", (x, y, b + .03), (.19, .19, .04), gold); tube("stem", [Vector((x, y, b)), Vector((x, y, b + h / 2)), Vector((x, y, b + h))], [.028] * 3, gold); ball("knob", (x, y, b + h * .55), (.06, .06, .05), gold); ball("cup", (x, y, b + h), (.11, .11, .035), gold)
    tube("wax", [Vector((x, y, b + h)), Vector((x, y, b + h + .2)), Vector((x, y, b + h + .42))], [.048] * 3, wax); ball("flame", (x, y, b + h + .53), (.028, .028, .075), flame)
    l = bpy.data.lights.new("fl", "POINT"); l.energy = 9; l.color = srgb("#ffb765")[:3]; l.shadow_soft_size = .1; o = bpy.data.objects.new("fl", l); o.location = (x, y - .1, b + h + .6); S.collection.objects.link(o)
# gold butterflies
wing = [(0, 0), (.10, .30), (.36, .58), (.70, .62), (.82, .40), (.66, .10), (.34, -.03), (.52, -.24), (.46, -.52), (.26, -.56), (.08, -.28)]
def butterfly(at, s, rot, m):
    r = bpy.data.objects.new("bf", None); S.collection.objects.link(r); r.location = at; r.scale = (s,) * 3; r.rotation_euler = rot
    for k in (-1, 1):
        n = len(wing); pts = []
        for i in range(n):
            a, b, c_, d = [Vector(wing[(i + q) % n]) for q in (-1, 0, 1, 2)]
            for j in range(8): u = j / 8; pts.append(.5 * ((2 * b) + (c_ - a) * u + (2 * a - 5 * b + 4 * c_ - d) * u * u + (3 * b - a - 3 * c_ + d) * u ** 3))
        o = mesh("wing", [(p.x * k * math.cos(.6), -p.x * math.sin(.6), p.y) for p in pts], [tuple(range(len(pts)))], [m], thick=.02, shade=False, seam=False); o.parent = r
    o = ball("bod", (0, 0, 0), (.035, .035, .22), gold); o.parent = r
rose = base("rosegold", "#f0a9bd", .2, .85); lilac = base("lilac", "#b99cf0", .2, .8)
for at, s, rot, m in (((-4.35, -.6, .75), .36, (0, .4, .3), gold), ((-6.75, -.8, .95), .30, (0, -.35, -.4), rose), ((5.0, -.6, 1.55), .36, (0, -.4, -.3), gold), ((6.2, -.7, 3.0), .30, (0, .5, .4), lilac), ((-3.2, -.7, 1.15), .28, (0, .3, .2), lilac), ((3.3, -.6, 4.35), .30, (0, -.4, .3), rose), ((.55, -.6, 4.25), .26, (0, .4, -.3), gold)): butterfly(at, s, rot, m)
area((-7.5, -4.5, 4.2), (-6, 0, 1), 2.4, 210, "#ffe9dc"); area((8.6, -4.5, 4.2), (6.3, 0, 1), 2.4, 190, "#efdcff"); area((1.8, -7.5, 2.5), (1.8, -3.6, -.5), 2.0, 60, "#ffe6dc")
for o in S.objects:
    if o.type == "LIGHT" and o.name.startswith("fl"): o.data.use_shadow = False
for a, v in (("shadow_pool_size", "1024"),):
    try: setattr(E, a, v)
    except Exception as e: print(a, e)
BOX = (1100, 290, 1980, 1240)  # the part where something moves: the only part that has to be a film
import time
def fixed(fr):
    pose(fr); cam.location = (0, -13.3, 1.86); cam.rotation_euler = (Vector((-.10, 0, 1.40)) - Vector((0, -13.3, 1.86))).to_track_quat("-Z", "Y").to_euler()
if MODE == "plate": fixed(0); S.render.filepath = out; bpy.ops.render.render(write_still=True); print("BACKDROP", flush=True)
else:
    a, b, st = map(int, MODE.split(":")); R_ = S.render; R_.use_border = R_.use_crop_to_border = True
    R_.border_min_x, R_.border_max_x, R_.border_min_y, R_.border_max_y = BOX[0] / 2400, BOX[2] / 2400, 1 - BOX[3] / 1600, 1 - BOX[1] / 1600
    for o, *_ in dust: o.hide_render = False
    for fr in range(a, b, st):
        f = f"{out}/{fr:04d}.png"
        if os.path.exists(f): continue
        t0 = time.time(); fixed(fr); R_.filepath = f; bpy.ops.render.render(write_still=True); print("FRAME", fr, round(time.time() - t0, 1), flush=True)
