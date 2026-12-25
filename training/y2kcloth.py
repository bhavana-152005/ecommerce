"""Original Bellevoix Y2K clothes: patterns cut, sewn and draped with simulated cloth.
blender -b --factory-startup -P y2kcloth.py -- out px name[,name] [frames]"""
import os
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "y2k.py"), encoding="utf-8-sig").read()
I = SRC.index("PIECES={"); J = SRC.index("for name in (NAMES.split")
exec(SRC[:I])
SWAP = {}; _srgb = srgb
def srgb(h): return _srgb(SWAP.get(h, h))
import mathutils


def cloth(o, pin=None, gravity=1, pressure=0, stiff=12, bend=.4, shrink=0, mass=.25, selfc=True, air=1.5):
    c = o.modifiers.new("c", "CLOTH"); s = c.settings; s.quality = 6; s.mass = mass; s.air_damping = air
    s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .5; s.bending_stiffness = bend
    s.effector_weights.gravity = gravity; s.shrink_min = shrink
    if pin:
        g = o.vertex_groups.new(name="p")
        for i, w in pin.items(): g.add([i], w, "REPLACE")
        s.vertex_group_mass = "p"; s.pin_stiffness = 5
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    k = c.collision_settings; k.distance_min = .012; k.use_self_collision = selfc; k.self_distance_min = .010; k.collision_quality = 2
    c.point_cache.frame_end = 200


def drape(objs, frames, sub=1, thick=.012):
    for f in range(1, frames + 1): S.frame_set(f)
    d = bpy.context.evaluated_depsgraph_get()
    new = [bpy.data.meshes.new_from_object(o.evaluated_get(d)) for o in objs]
    for o, m in zip(objs, new):
        for k in range(3):  # air pressure pushes a loose garment about: put it back where it was
            was = [v.co[k] for v in o.data.vertices]; now = [v.co[k] for v in m.vertices]; d_ = (min(was)+max(was)-min(now)-max(now))/2
            for v in m.vertices: v.co[k] += d_
        o.modifiers.clear(); o.data = m
        for f in m.polygons: f.use_smooth = True
        s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
        if thick: t = o.modifiers.new("t", "SOLIDIFY"); t.thickness = thick; t.offset = -1
    S.frame_set(1)


def ring_mesh(rings, m):
    n = len(rings[0]); me = bpy.data.meshes.new("r")
    me.from_pydata([p for r in rings for p in r], [], [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(len(rings)-1) for j in range(n)])
    return add(bpy.data.objects.new("r", me), m)


TORSO = [(.95, .30, .17), (.80, .345, .21), (.66, .36, .25), (.45, .30, .20), (.28, .262, .175), (.10, .31, .215), (-.10, .365, .255), (-.3, .36, .25), (-.6, .33, .23)]
def bodyat(z):
    if z >= TORSO[0][0]: return TORSO[0][1:]
    for (a, x, y), (b, p, q) in zip(TORSO, TORSO[1:]):
        if z >= b: u = (a-z)/(a-b); u = u*u*(3-2*u); return x+(p-x)*u, y+(q-y)*u
    return TORSO[-1][1:]
def torso():
    rr = []
    for i in range(40):
        z = .95-1.55*i/39; x, y = bodyat(z)
        rr.append([(x*cos(a), y*sin(a)-(.045*max(0, -sin(a))**2*math.exp(-((z-.68)/.13)**2)), z) for a in A])
    o = ring_mesh(rr, mat("#ffffff")); o.modifiers.new("k", "COLLISION"); o.collision.thickness_outer = .012; o.collision.cloth_friction = 8
    o.hide_render = True; return o
def organ(a, k, ph, t=0):
    """Cloth folds: round ridges, narrow valleys, uneven widths that drift as they fall."""
    w = a+.16*sin(3*a+ph[0]+.7*t)+.07*sin(7*a+ph[1]-1.1*t)
    return abs(sin(w*k/2+ph[2]+.25*t*sin(2*a+ph[3])))**.75-.62
def skirt(z0, z1, m, r0, flare, n=360, rows=70, folds=18, amp=.10, ease=.85, seed=1, sweep=.05, train=0):
    random.seed(seed); ph = [random.random()*6 for _ in range(4)]; rr = []
    for i in range(rows+1):
        t = i/rows; row = []
        for j in range(n):
            a = 2*pi*j/n; f = amp*(.10+t)*organ(a, folds, ph, t)+amp*.35*t*sin(5*a+ph[1]+t)
            g = 1+(flare-1)*t**ease+.10*(flare-1)*sin(pi*t)
            row.append((r0[0]*(g+f*flare)*cos(a)+sweep*t*t, r0[1]*(g*1.12+f*flare)*sin(a)+train*t**3*max(0, sin(a)), z0+(z1-z0)*t+.03*t**6*sin(folds/2*a+ph[2])))
        rr.append(row)
    return ring_mesh(rr, m), n
def finish(o, thick=.012):
    s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1; q = o.modifiers.new("t", "SOLIDIFY"); q.thickness = thick; q.offset = -1; return o
def pattern(out, opens, m, step=.045, gap=.03):
    """Two flat panels sewn along the outline except where it is open (neck, hem, cuffs)."""
    q = []; tag = []
    for i, (a, b) in enumerate(zip(out, out[1:]+out[:1])):
        k = max(1, round(math.dist(a, b)/step))
        for j in range(k): q.append((a[0]+(b[0]-a[0])*j/k, a[1]+(b[1]-a[1])*j/k)); tag.append((i in opens) and (j > 0 or (i-1) % len(out) in opens))
    nb = len(q)
    def inside(x, y):
        c = False
        for (x1, y1), (x2, y2) in zip(q, q[1:]+q[:1]):
            if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
        return c
    pts = list(q); xs = [p[0] for p in q]; ys = [p[1] for p in q]; y = min(ys); r = 0
    while y < max(ys):
        x = min(xs)+(step/2 if r % 2 else 0)
        while x < max(xs):
            if inside(x, y) and min((x-a)**2+(y-b)**2 for a, b in q) > (step*.6)**2: pts.append((x, y))
            x += step
        y += step*.866; r += 1
    v2, _, f2, _, _, _ = mathutils.geometry.delaunay_2d_cdt([Vector(p) for p in pts], [(i, (i+1) % nb) for i in range(nb)], [], 1, 1e-5)
    shared = {i for i in range(nb) if not tag[i]}
    v = [(p.x, 0 if i in shared else -gap, p.y) for i, p in enumerate(v2)]; back = {}
    for i, p in enumerate(v2):
        if i in shared: back[i] = i
        else: back[i] = len(v); v.append((p.x, gap, p.y))
    me = bpy.data.meshes.new("pt"); me.from_pydata(v, [], [tuple(x) for x in f2]+[tuple(back[i] for i in reversed(x)) for x in f2]); me.update()
    return add(bpy.data.objects.new("pt", me), m)
def trim(o, rad, m):
    """A rib along every open edge: neck, cuffs and hem."""
    import collections
    count = collections.Counter(e for f in o.data.polygons for e in f.edge_keys); link = collections.defaultdict(list)
    for (a, b), k in count.items():
        if k == 1: link[a].append(b); link[b].append(a)
    seen = set()
    for s in list(link):
        if s in seen: continue
        loop = [s]; seen.add(s)
        while True:
            nx = [q for q in link[loop[-1]] if q not in seen]
            if not nx: break
            loop.append(nx[0]); seen.add(nx[0])
        if len(loop) > 8:
            pts = [o.data.vertices[i].co.copy() for i in loop]
            for _ in range(4): pts = [(pts[i-1]+pts[i]*2+pts[(i+1) % len(pts)])/4 for i in range(len(pts))]
            tube([tuple(q) for q in pts], rad, m, True)
def surf(o):
    bpy.context.view_layer.update(); return mathutils.bvhtree.BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
def on(b, x, z): return b.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))[:2]
def bodice(top, bot, m, peak=.10, dip=0, ease=1.045):
    rr = []
    for i in range(27):
        t = i/26; row = []
        for a in A:
            up = peak*(math.exp(-((cos(a)-.42)/.25)**2)+math.exp(-((cos(a)+.42)/.25)**2))*(sin(a) < 0)*(1-t)**3
            z = top+(bot-top)*t+up-dip*max(0, -sin(a))**8*t**3; x, y = bodyat(z)
            row.append((x*ease*cos(a), y*ease*sin(a)-(.05*max(0, -sin(a))**2*math.exp(-((z-.68)/.13)**2)), z))
        rr.append(row)
    return loft(rr, m, thick=.022)
def cotton(col, rough=.75, scale=140, strength=.12):
    m = mat(col, rough, 0, Sheen_Weight=.35); t = m.node_tree; n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
    c = t.nodes.new("ShaderNodeTexCoord"); t.links.new(c.outputs["Object"], n.inputs["Vector"]); b = t.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength; b.inputs["Distance"].default_value = .01
    t.links.new(n.outputs[0], b.inputs["Height"]); t.links.new(b.outputs[0], t.nodes["Principled BSDF"].inputs["Normal"]); return m
SILK = lambda c, r=.3: mat(c, r, 0, Sheen_Weight=.3, Specular_IOR_Level=.7, Anisotropic=.4)
def mirror(h): return h+[(-x, y) for x, y in reversed(h) if abs(x) > 1e-6]
def side(out, a, b):
    """The number of the outline edge between two pattern points, and of its mirror."""
    return {i for i in range(len(out)) for p, q in ((a, b), (b, a), ((-a[0], a[1]), (-b[0], b[1])), ((-b[0], b[1]), (-a[0], a[1]))) if math.dist(out[i], p)+math.dist(out[(i+1) % len(out)], q) < 1e-5}
def opened(out, *pairs): return set().union(*[side(out, a, b) for a, b in pairs])


# ------------------------------ clothes ------------------------------
def slip():
    m = SILK("#bcd7ff", .26); random.seed(3); ph = [random.random()*6 for _ in range(4)]; rr = []; n = 260
    for i in range(111):
        t = i/110; row = []
        for j in range(n):
            a = 2*pi*j/n; f = front(a); z = .80-1.42*t; x, y = bodyat(z); s = sin(a) < 0; k = cos(a)
            cowl = 0
            for d, h in ((.06, .055), (.135, .045), (.21, .034), (.29, .022)):  # soft scoops hanging from the straps
                line = d-.62*k*k; cowl += h*math.exp(-((t-line-.02)/.020)**2)*max(0, 1-abs(k)/.62)**.6*s
            drift = .020*sin(3*a+5*t+ph[0])*max(0, t-.15)+.05*max(0, t-.35)*(organ(a, 11, ph, t)*.9)*min(1, (t-.35)*3 if t > .35 else 0)
            pull = .010*sin(26*(t+.35*k)+ph[1])*math.exp(-((t-.42)/.13)**2)
            e = 1.05+.14*max(0, t-.35)
            up = (-.15*f**3+.07*math.exp(-((abs(k)-.55)/.15)**2)*s)*(1-t)**5
            row.append(((x*e+drift+pull)*k, (y*e+drift+pull)*sin(a)-.05*f**2*math.exp(-((z-.68)/.13)**2)-cowl, z+up+.17*k*t**3))
        rr.append(row)
    o = ring_mesh(rr, m); finish(o)
    for s in (-1, 1): tube([(s*.19, -.21, .84), (s*.187, -.21, .98), (s*.17, -.10, 1.18), (s*.165, .03, 1.19), (s*.17, .15, 1.0), (s*.18, .185, .80)], .008, m)
    puffy(star(.07), .004, CHROME(), (.19, -.235, .84), fat=.016); lace = mat("#f4f8ff", .5)
    for j in range(0, n, 3): v = rr[-1][j]; ball((v[0], v[1], v[2]-.006), .014, lace, 8)
def gown():
    m = SILK("#c9a2f2", .3); bodice(.80, .20, m, dip=.12)
    o, n = skirt(.25, -1.42, m, (.275, .19), 2.9, folds=22, amp=.17, ease=.8, seed=4); finish(o)
    t = PEARL("#fff8ff"); me = o.data; random.seed(5)
    for _ in range(170):
        i = int(2+66*random.random()**1.7); v = me.vertices[i*n+random.randrange(n)]; ball(tuple(v.co+v.normal*.008), .009+.009*random.random(), t, 8)
    for s in (-1, 1): bow(m, (s*.30, -.10, .86), .11, .018)
def bubble():
    m = SILK("#ff86b4", .3); bodice(.80, .20, m); n = 360; rr = []; random.seed(6); ph = [random.random()*6 for _ in range(4)]
    for i in range(71):
        t = i/70; r = lerp(t, [(0, .27), (.22, .47), (.55, .60), (.85, .52), (1, .37)]); g = sin(pi*t)**.45
        rr.append([((r+.095*g*organ(a, 17, ph, t)+.02*g*sin(9*a+9*t))*cos(a), (r*.88+.095*g*organ(a, 17, ph, t))*sin(a), .24-.64*t+.02*sin(5*a)*g) for a in [2*pi*j/n for j in range(n)]])
    finish(ring_mesh(rr, m))
    b = SILK("#ffd9e8", .35)
    o = pattern([(-.05, -.05), (-.42, -.20), (-.46, .0), (-.42, .20), (-.05, .05), (.05, .05), (.42, .20), (.46, .0), (.42, -.20), (.05, -.05)], set(), b, .03, .01)
    cloth(o, None, 0, 7, stiff=10, bend=.1, selfc=False); drape([o], 22, thick=0); o.location = (0, -.27, .24); o.scale = (.62,)*3; ball((0, -.30, .24), .045, b)
def lehenga():
    m = SILK("#8a1f5c", .36); g = mat("#e2b04a", .22, 1); bodice(.80, .37, m)
    o, n = skirt(.14, -1.42, m, (.30, .21), 2.6, folds=20, amp=.12, ease=.9, seed=2, sweep=0); finish(o); me = o.data
    V = lambda i, j: me.vertices[i*n+j % n]
    for i, r in ((69, .016), (65, .008), (1, .014)): tube([tuple(V(i, j).co+V(i, j).normal*.012) for j in range(0, n, 2)], r, g, True)
    for row, i in enumerate((58, 46, 35, 24, 14)):
        for j in range(0, n, (15, 18, 24, 30, 36)[row]):
            v = V(i, j+row*3); puffy(star(.052-.005*row, k=5 if row % 2 else 8), .002, g, tuple(v.co+v.normal*.012), tuple(v.normal.to_track_quat("Z", "Y").to_euler()), fat=.008)
    for j in range(0, n, 4): v = V(67, j); ball(tuple(v.co+v.normal*.012), .012, g, 8)
    for z in (.385, .415):
        for k in range(48): a = 2*pi*k/48; x, y = bodyat(z); ball((x*1.08*cos(a), y*1.08*sin(a)-.004, z), .011, g, 8)
    puffy(star(.09), .004, g, (0, -.335, .68), fat=.02)
def tee():
    m = cotton("#fff4f8"); h = [(0, .62), (.12, .64), (.20, .76), (.42, .70), (.74, .42), (.60, .26), (.42, .38), (.38, .05), (.40, -.30), (0, -.30)]; out = mirror(h)
    o = pattern(out, opened(out, h[0:2], h[1:3], h[4:6], h[8:10]), m, .04); cloth(o, None, 0, 3.2, stiff=14, bend=.5, shrink=.02, selfc=False); drape([o], 34); trim(o, .020, cotton("#ff8dbd")); b = surf(o); k = GEM("#ff5fa8")
    for q in heart(.22, 40):
        p, _ = on(b, q[0], q[1]+.14)
        if p: ball(tuple(p), .0165, k, 8)
    for q in heart(.13, 24):
        p, _ = on(b, q[0], q[1]+.15)
        if p: ball(tuple(p), .012, GEM("#e8ecf6"), 8)
def parachute():
    m = SILK("#c4ccd8", .34); h = [(0, .95), (.42, .95), (.54, .66), (.70, .1), (.80, -.6), (.70, -.98), (.17, -.98), (.08, -.6), (.03, 0)]
    out = h+[(0, .36)]+[(-x, y) for x, y in reversed(h) if x]
    o = pattern(out, opened(out, h[0:2], h[5:7]), m, .042); cloth(o, None, 0, 3.6, stiff=9, bend=.12, shrink=-.08, selfc=False); drape([o], 36); trim(o, .026, m); b = surf(o); r = mat("#8d97a8", .4)
    for s in (-1, 1):
        q = pattern([(-.12, -.15), (.12, -.15), (.12, .15), (-.12, .15)], set(), m, .03, .01); cloth(q, None, 0, 5, stiff=12, bend=.2, selfc=False); drape([q], 18, thick=0)
        p, _ = on(b, s*.42, -.05); y = p.y if p else -.2; q.location = (s*.42, y-.01, -.05); q.rotation_euler = (0, 0, s*.35); q.scale = (1, .45, 1); ball((s*.42, y-.045, .05), .018, CHROME(), 16)
    p, _ = on(b, 0, .88); puffy(star(.085), .004, CHROME(), (0, (p.y if p else -.1)-.02, .88), fat=.02)
def bomber():
    m = SILK("#ffb7d5", .22); h = [(0, .60), (.15, .66), (.24, .74), (.46, .66), (.92, .02), (.76, -.10), (.47, .30), (.46, -.28), (0, -.28)]; out = mirror(h)
    o = pattern(out, opened(out, h[0:2], h[1:3], h[4:6], h[7:9]), m, .04); cloth(o, None, 0, 6, stiff=9, bend=.08, shrink=-.07, selfc=False); drape([o], 36); trim(o, .034, cotton("#fff0f6", .7, 60, .3)); b = surf(o)
    pts = [p for p in (on(b, 0, .54-.78*i/14)[0] for i in range(15)) if p]; pts = [tuple(p+Vector((0, -.012, 0))) for p in pts]
    if len(pts) > 5: tube(pts, .016, CHROME()); puffy(heart(.055), .004, CHROME("#ff6fae"), (0, pts[2][1]-.03, pts[2][2]-.05), fat=.02)
def maxi():
    m = cotton("#5f86c4", .8, 190, .35); o, n = skirt(.10, -1.40, m, (.33, .235), 1.7, folds=11, amp=.07, ease=.95, seed=8, sweep=0); finish(o); me = o.data; V = lambda i, j: me.vertices[i*n+j % n]
    tube([tuple(V(1, j).co+V(1, j).normal*.02) for j in range(0, n, 2)], .028, CHROME(), True)
    for i in (66, 68): tube([tuple(V(i, j).co+V(i, j).normal*.008) for j in range(n)], .0035, mat("#f0c987", .5), True)
    for i in (12, 27, 42, 56):
        for j in range(0, n, 20):
            v = V(i, j+(10 if i in (27, 56) else 0)); puffy(star(.05), .002, CHROME(), tuple(v.co+v.normal*.008), tuple(v.normal.to_track_quat("Z", "Y").to_euler()), fat=.008)
PIECES = {"slip": ("#a9c4f7", 1.4, slip, 1.42), "gown": ("#b893ee", 1.4, gown, 1.26), "bubble": ("#ff9cc4", 1.25, bubble, 1.6), "lehenga": ("#e8a0c4", 1.4, lehenga, 1.22),
          "tee": ("#c9b2f7", 1.0, tee, 2.0), "parachute": ("#aab4cc", 1.4, parachute, 1.3), "bomber": ("#c3b0f5", 1.0, bomber, 1.95), "maxi": ("#a8bff0", 1.4, maxi, 1.4)}
LIFT = {"slip": -.22, "gown": .3, "bubble": -.2, "lehenga": .35, "tee": -.2, "parachute": 0, "bomber": -.2, "maxi": .65}
exec(SRC[I:J].replace("PIECES=", "MORE="))
PIECES.update(MORE)
# ------------------------------ second drop ------------------------------
def tiered():
    m = cotton("#ffe08a", .7, 170, .15); b = SILK("#ff9cc4", .3); bodice(.80, .24, m)
    for k, (z0, z1, r, fl) in enumerate(((.28, -.30, (.275, .19), 1.75), (-.24, -.84, (.44, .33), 1.5), (-.78, -1.42, (.62, .47), 1.4))):
        o, n = skirt(z0, z1, m, r, fl, folds=16+6*k, amp=.09, ease=.7, seed=11+k, sweep=0); finish(o); me = o.data
        for i in (68,): tube([tuple(me.vertices[i*n+j].co+me.vertices[i*n+j].normal*.012) for j in range(0, n, 2)], .011, b, True)
    bow(b, (0, -.275, .27), .15, .018)
    for s in (-1, 1): strap(s*.20, .84, 1.16, b, .014, -.215, .19)
def disco():
    m = mat("#cfd6e6", .3, .7); g = CHROME("#eef1fa"); b = bodice(.80, .22, m); o, n = skirt(.27, -.62, m, (.275, .19), 1.95, folds=12, amp=.07, ease=.8, seed=9, sweep=0); finish(o)
    for q, w, ri, rj in ((b, len(A), 1, 3), (o, n, 4, 7)):
        me = q.data; me.update(); rows = len(me.vertices)//w
        for i in range(1, rows, ri):
            for j in range((i//ri % 2)*(rj//2), w, rj):
                v = me.vertices[i*w+j]; nn = v.normal if v.normal.x*v.co.x+v.normal.y*v.co.y > 0 else -v.normal
                d = ball(tuple(v.co+nn*.014), .017, g, 8); d.scale = (.017, .017, .005); d.rotation_euler = nn.to_track_quat("Z", "Y").to_euler()
    for s in (-1, 1): tube([(s*.17, -.245, .87), (s*.12, -.19, 1.05), (s*.05, -.02, 1.22), (0, .03, 1.24)], .013, g)
    puffy(star(.10), .004, CHROME("#ffb3d6"), (0, -.29, .24), fat=.022)
def anarkali():
    m = SILK("#e0527e", .36); g = mat("#f0c25e", .2, 1); bodice(.82, .34, m, peak=.05); o, n = skirt(.38, -1.42, m, (.262, .178), 3.0, folds=26, amp=.085, ease=.92, seed=21, sweep=0); finish(o); me = o.data
    V = lambda i, j: me.vertices[i*n+j % n]
    for i, r in ((69, .017), (64, .008), (61, .008), (2, .016)): tube([tuple(V(i, j).co+V(i, j).normal*.012) for j in range(0, n, 2)], r, g, True)
    for j in range(0, n, 20): tube([tuple(V(i, j).co+V(i, j).normal*.010) for i in range(3, 61, 3)], .0055, g)
    for j in range(0, n, 10):
        v = V(66, j); puffy(star(.036, k=8), .002, g, tuple(v.co+v.normal*.010), tuple(v.normal.to_track_quat("Z", "Y").to_euler()), fat=.006)
    for j in range(10, n, 20):
        for i in (20, 34, 48): v = V(i, j); puffy(heart(.030+.0004*i), .002, g, tuple(v.co+v.normal*.012), tuple(v.normal.to_track_quat("Z", "Y").to_euler()), fat=.008)
    for r, z in enumerate((.70, .64, .58)):
        for k in range(-7+r, 8-r):
            x, y = bodyat(z); a = -pi/2+k*.115; ball((x*1.08*cos(a), y*1.09*sin(a)-.05*math.exp(-((z-.68)/.13)**2)*max(0, -sin(a))**2-.008, z-.0016*k*k), .016, g if (k+r) % 2 else PEARL(), 10)
    for s in (-1, 1): strap(s*.22, .82, 1.15, m, .034, -.20, .19)
def heartbag():
    m = mat("#ff4f8f", .1, 0, Coat_Weight=1); puffy(heart(.82), .05, m, (0, 0, -.22), fat=.26); c = CHROME()
    outline([(x*1.0, y) for x, y in heart(.835)], .022, c, (0, 0, -.22))
    pts = [(.62*cos(pi*i/22), .02, .30+.72*sin(pi*i/22)) for i in range(23)]
    for p in pts: ball(p, .056, PEARL(), 24)
    puffy(star(.13), .01, c, (0, -.40, -.06), fat=.03)
    for i in range(7): ball((.60, -.10, .22-.06*i), .022, PEARL(), 16)
    puffy(heart(.10), .01, CHROME("#ffd3e6"), (.60, -.12, -.26), fat=.03)
def moonbag():
    m = SILK("#bfa2f5", .24); c = CHROME(); q = [(.92*cos(pi+pi*i/40), .72*sin(pi+pi*i/40)) for i in range(41)]+[(.92*cos(pi*i/40), -.24*sin(pi*i/40)*1.0) for i in range(1, 40)]
    puffy(q, .05, m, (0, 0, .02), fat=.20); tube([(.90*cos(pi*i/30), -.015, .02-.23*sin(pi*i/30)) for i in range(31)], .018, c)
    for s in (-1, 1): ball((s*.90, 0, .03), .05, c, 20)
    tube([(-.90, 0, .04), (-.74, .02, .62), (-.32, .03, .98), (.32, .03, .98), (.74, .02, .62), (.90, 0, .04)], .042, m)
    for x, z, s in ((0, -.44, .20), (-.36, -.36, .11), (.36, -.36, .11)): puffy(star(s), .008, c, (x, -.335+.16*abs(x), z), fat=.03)
def hoops():
    for s in (-1, 1):
        c = CHROME("#ffe0a3"); x = s*.46; tube([(x+.36*cos(a), -.02*s, .16+.36*sin(a)) for a in A[::4]], .036, c, True)
        ball((x, -.03, .57), .062, GEM("#ff9ecb"), 12); puffy(heart(.15), .01, mat("#ff5f9f", .08, Coat_Weight=1), (x, -.05, .10), fat=.05)
        for k, d in enumerate((-.22, 0, .22)):
            z = .16-.36*(1-(d/.36)**2)**.5; L = .16+.10*(k == 1); tube([(x+d, -.02, z), (x+d, -.02, z-L)], .006, c); puffy(star(.075), .004, c, (x+d, -.03, z-L-.06), fat=.02)
def tiara():
    c = CHROME(); at = lambda u: (.88*sin(u), -.62*cos(u)+.25)
    for z in (-.32, -.20): tube([(*at(-1.35+2.7*i/40), z) for i in range(41)], .022, c)
    for i in range(27): u = -1.30+2.6*i/26; ball((*at(u), -.26), .026, GEM("#ffffff" if i % 2 else "#ff9ecb"), 8)
    for k in range(-4, 5):
        u = k*.29; x, y = at(u); h = .52*cos(u*.95)+.06; tube([(*at(u-.13), -.20), (x, y, -.20+h*.78), (*at(u+.13), -.20)], .014, c)
        z = -.13+h*.62; (puffy(heart(.12 if k else .19), .01, mat("#ff6fae", .08, Coat_Weight=1), (x, y-.01, z), (pi/2, 0, u), fat=.04) if k % 2 == 0 else puffy(star(.10), .006, c, (x, y-.01, z), (pi/2, 0, u), fat=.025)); ball((x, y-.01, -.10+h*.18), .030, PEARL(), 16)
def hairbow():
    m = SILK("#ff9cc4", .26); random.seed(3)
    for s in (-1, 1):
        q = soften([(s*x, y) for x, y in ((.02, .10), (.30, .42), (.72, .56), (.92, .30), (.90, -.12), (.68, -.34), (.28, -.18), (.02, -.08))], 0); puffy(dense(q, 10), .02, m, (0, -.02, .20), (pi/2, 0, -s*.18), fat=.15)
        puffy(dense([(s*x, y) for x, y in ((.0, 0), (.16, -.02), (.50, -.86), (.36, -.80), (.24, -.92))], 10), .01, m, (0, .04, .12), fat=.045)
    puffy(dense([(-.13, .15), (.13, .15), (.15, -.15), (-.15, -.15)], 8), .03, m, (0, -.16, .20), fat=.09)
    for a in A[::6]: ball((.105*cos(a), -.275, .20+.105*sin(a)), .020, PEARL(), 12)
    puffy(star(.085), .004, CHROME(), (0, -.285, .20), fat=.02)
PIECES.update({"tiered": ("#9fdcc4", 1.4, tiered, 1.26), "disco": ("#b7a4f2", 1.25, disco, 1.55), "anarkali": ("#f7c3d6", 1.4, anarkali, 1.22), "heartbag": ("#ffc2da", 1.0, heartbag, 1.28), "moonbag": ("#a9c8fb", 1.0, moonbag, 1.2),
               "hoops": ("#c7b2f8", 1.0, hoops, 1.8), "tiara": ("#ffb9d4", .8, tiara, 1.3), "hairbow": ("#b4cdfb", 1.0, hairbow, 1.22)})
LIFT.update({"tiered": .4, "disco": -.35, "anarkali": .36, "tiara": -.05, "moonbag": -.1})
BASE = {"tee2": ("tee", "#a9c8fb", {"#fff4f8": "#1d1826", "#ff8dbd": "#b79bf5", "#ff5fa8": "#b79bf5"}), "parachute2": ("parachute", "#c9b2f7", {"#c4ccd8": "#ff9fc6", "#8d97a8": "#d8649a"}),
        "bomber2": ("bomber", "#ffbcd6", {"#ffb7d5": "#cdd6e6", "#fff0f6": "#2b2338", "#ff6fae": "#8db8ff"}), "pleat2": ("pleat", "#a9e0cc", {"#8fb7f2": "#ff8fbd"}), "disco2": ("disco", "#ffb3d3", {"#cfd6e6": "#e4a7c4", "#eef1fa": "#ffd0e4", "#ffb3d6": "#eef1fa"}),
        "anarkali2": ("anarkali", "#bfaef3", {"#e0527e": "#3e2557"}), "moonbag2": ("moonbag", "#c4e6da", {"#bfa2f5": "#ff7fb0"}),
        "slip2": ("slip", "#e8a9c0", {"#bcd7ff": "#5c0f2c", "#f4f8ff": "#e9b8c8"}), "gown2": ("gown", "#b9a0ea", {"#c9a2f2": "#2b1547"}),
        "bubble2": ("bubble", "#ffa9cb", {"#ff86b4": "#17121d", "#ffd9e8": "#ff8fbd"}), "lehenga2": ("lehenga", "#a9e0cc", {"#8a1f5c": "#d9f3e6", "#e2b04a": "#c9ccd6"}),
        "corset2": ("corset", "#c9b0f4", {"#f3a6c8": "#1c1524", "#ffd6e8": "#5b4570", "#ffffff": "#ff9cc9"}), "bag2": ("bag", "#ffb0cf", {"#efe3ff": "#ffd3e5", "#c8a2f5": "#ff5f9f", "#f4eaff": "#fff0f7", "#ffc4e0": "#ff6fa8"}),
        "shades2": ("shades", "#b4d0fb", {"#ff5fa8": "#4f8df5", "#ff9ccb": "#a5caff"}), "maxi2": ("maxi", "#ffb7d2", {"#5f86c4": "#ff93bd", "#f0c987": "#ffffff"})}
SWAPS = {}
for k, (of, bg_, sw) in BASE.items(): PIECES[k] = (bg_,)+PIECES[of][1:]; LIFT[k] = LIFT.get(of, 0); SWAPS[k] = sw
exec(SRC[J:].replace("make(); ROOT", "SWAP.clear(); SWAP.update(SWAPS.get(name, {})); make(); SWAP.clear(); ROOT").replace("ROOT.scale=(size,)*3", "ROOT.scale=(size,)*3; ROOT.location=(0,0,LIFT.get(name,0)*size)"))
