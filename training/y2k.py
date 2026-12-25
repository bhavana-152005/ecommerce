"""Original Bellevoix Y2K pieces, modelled from scratch. blender -b --factory-startup -P y2k.py -- out px name[,name] [frames]"""
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, Euler
from math import pi, sin, cos
OUT, PX, NAMES = sys.argv[sys.argv.index("--")+1:][:3]; FR = int((sys.argv[sys.argv.index("--")+1:]+[0])[3]) if len(sys.argv[sys.argv.index("--")+1:])>3 else 0
PX=int(PX)
def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(col,rough=.4,metal=0,**k):
    m=bpy.data.materials.new("m"); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=srgb(col); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    for a,v in k.items(): b.inputs[a.replace("_"," ")].default_value=v
    return m
def satin(col,bump=.12,scale=2.2,rough=.27):
    m=mat(col,rough,0,Sheen_Weight=.35,Specular_IOR_Level=.75,Anisotropic=.5); t=m.node_tree; n=t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=1.2
    c=t.nodes.new("ShaderNodeTexCoord"); mp=t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(1.6,1.6,.45); t.links.new(c.outputs["Object"],mp.inputs[0]); t.links.new(mp.outputs[0],n.inputs["Vector"])
    b=t.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value=bump*4; b.inputs["Distance"].default_value=.09; t.links.new(n.outputs[0],b.inputs["Height"]); t.links.new(b.outputs[0],t.nodes["Principled BSDF"].inputs["Normal"]); return m
CHROME=lambda c="#e9ecf4": mat(c,.09,1); PEARL=lambda c="#fbf1ea": mat(c,.16,0,Coat_Weight=1,Sheen_Weight=.4,Specular_IOR_Level=.8); GEM=lambda c="#ffffff": mat(c,.04,.85,Coat_Weight=1)
def add(o,m,smooth=True):
    bpy.context.collection.objects.link(o); o.data.materials.append(m); o.parent=ROOT
    if smooth and o.type=="MESH":
        for f in o.data.polygons: f.use_smooth=True
    return o
def loft(rings,m,close=True,thick=.012,sub=1):
    n=len(rings[0]); v=[p for r in rings for p in r]; f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(rings)-1) for j in range(n if close else n-1)]
    me=bpy.data.meshes.new("l"); me.from_pydata(v,[],f); o=add(bpy.data.objects.new("l",me),m)
    if sub: s=o.modifiers.new("s","SUBSURF"); s.levels=s.render_levels=sub
    t=o.modifiers.new("t","SOLIDIFY"); t.thickness=thick; t.offset=0; return o
def tube(pts,r,m,closed=False,taper=None):
    c=bpy.data.curves.new("t","CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=5; c.resolution_u=8; s=c.splines.new("NURBS"); s.points.add(len(pts)-1); s.order_u=4; s.use_cyclic_u=closed; s.use_endpoint_u=not closed
    for p,q in zip(s.points,pts): p.co=(*q,1)
    return add(bpy.data.objects.new("t",c),m)
def plate(pts,depth,m,bevel=.02,at=(0,0,0),rot=(pi/2,0,0),hole=None):
    c=bpy.data.curves.new("p","CURVE"); c.dimensions="2D"; c.fill_mode="BOTH"; c.extrude=depth; c.bevel_depth=bevel; c.bevel_resolution=5
    for q in [pts]+([hole] if hole else []):
        s=c.splines.new("POLY"); s.points.add(len(q)-1); s.use_cyclic_u=True
        for p,x in zip(s.points,q): p.co=(x[0],x[1],0,1)
    o=add(bpy.data.objects.new("p",c),m); o.location=at; o.rotation_euler=rot; return o
def heart(s=1,n=72,dy=0): return [(s*.0625*16*sin(t)**3, s*.0625*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))+dy) for t in [2*pi*i/n for i in range(n)]]
def star(s=1,inner=.46,k=5,soft=0): return [((s if i%2==0 else s*inner)*sin(pi*i/k),(s if i%2==0 else s*inner)*cos(pi*i/k)) for i in range(2*k)]
def ball(p,r,m,seg=24):
    key=(id(m),seg)
    if key not in BALLS:
        me=bpy.data.meshes.new("b"); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=seg//2,radius=1); bm.to_mesh(me); bm.free(); me.materials.append(m)
        for f in me.polygons: f.use_smooth=seg>8
        BALLS[key]=me
    o=bpy.data.objects.new("b",BALLS[key]); bpy.context.collection.objects.link(o); o.parent=ROOT; o.location=p; o.scale=(r,)*3; return o
def soften(pts,k):
    for _ in range(k): pts=[((pts[i-1][0]+2*pts[i][0]+pts[(i+1)%len(pts)][0])/4,(pts[i-1][1]+2*pts[i][1]+pts[(i+1)%len(pts)][1])/4) for i in range(len(pts))]
    return pts
def dense(pts,n=12): return [(a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n) for a,b in zip(pts,pts[1:]+pts[:1]) for j in range(n)]
def puffy(pts,depth,m,at=(0,0,0),rot=(pi/2,0,0),fat=.09):
    """An inflated shape, like a foil balloon: no sharp folds at the points."""
    pts=soften(dense(pts,12),14) if len(pts)<20 else soften(pts,2); n=len(pts); cx=sum(x for x,_ in pts)/n; cy=sum(y for _,y in pts)/n; v=[]; f=[]; K=12
    for s in (1,-1):
        for k in range(K+1):
            u=k/K; h=(depth+fat*1.25)*(1-u**2.6)**.5
            for x,y in pts: v.append((cx+(x-cx)*max(u,.001),cy+(y-cy)*max(u,.001),s*h))
    for s in (0,1):
        o=s*(K+1)*n
        for k in range(K):
            for q in range(n): a=o+k*n+q; b=o+k*n+(q+1)%n; f.append((a,b,b+n,a+n) if s==0 else (a,a+n,b+n,b))
    me=bpy.data.meshes.new("u"); me.from_pydata(v,[],f); o=add(bpy.data.objects.new("u",me),m); w=o.modifiers.new("w","WELD"); w.merge_threshold=.0008; o.location=at; o.rotation_euler=rot; return o
def outline(pts,r,m,at,turn=0): 
    c,s=cos(turn),sin(turn); return tube([(at[0]+x*c,at[1]+x*s,at[2]+y) for x,y in pts],r,m,True)
def glass(pts,m,at,turn=0):
    me=bpy.data.meshes.new("g"); me.from_pydata([(x,0,y) for x,y in pts],[],[list(range(len(pts)))]); o=add(bpy.data.objects.new("g",me),m,False); o.location=at; o.rotation_euler=(0,0,turn); return o
A=[2*pi*j/96 for j in range(96)]
def body(z,rx,ry,m,x=0,y=0): return [(x+rx*cos(a),y+ry*sin(a),z) for a in A]
front=lambda a: max(0,-sin(a))  # the side facing the camera
def lerp(t,k):
    for (a,x),(b,y) in zip(k,k[1:]):
        if t<=b: u=(t-a)/(b-a); u=u*u*(3-2*u); return x+(y-x)*u
    return k[-1][1]
def dress(top,hem,prof,m,neck=lambda a:0,fold=lambda t,a:0,hemw=lambda a:0,rows=30,thick=.012,ratio=.66):
    out=[]
    for i in range(rows+1):
        t=i/rows; r=lerp(t,prof); ring=[]
        for a in A:
            q=r+fold(t,a); z=top+(hem-top)*t+neck(a)*(1-t)**4+hemw(a)*t**4; ring.append((q*cos(a),q*ratio*sin(a)-(.05*front(a)**3*math.exp(-((t-.12)/.12)**2)),z))
        out.append(ring)
    return loft(out,m,thick=thick)
def strap(x,z0,ztop,m,r=.012,y0=-.24,y1=.22): return tube([(x,y0,z0),(x*.99,y0-.01,z0+.12),(x*.9,-.1,ztop),(x*.88,.04,ztop+.01),(x*.92,y1-.03,ztop-.18),(x*.95,y1,z0+.02)],r,m)
# ---------------- pieces: (background, height ratio, builder) ----------------
def slip():
    m=satin("#c9a7ec",.13); dress(.78,-.98,[(0,.37),(.12,.39),(.36,.29),(.58,.41),(1,.47)],m,neck=lambda a:-.17*front(a)**6+.05*math.exp(-((abs(cos(a))-.55)/.16)**2)*(front(a)>0),fold=lambda t,a:.02*sin(9*a+1)*max(0,t-.45)*2+.012*sin(17*a)*max(0,t-.6)*2,hemw=lambda a:.12*cos(a))
    for x in (-.21,.21): strap(x,.79,1.2,m,.009)
    lace=mat("#f6ecff",.6); 
    for j in range(64):
        a=2*pi*j/64; ball((.482*cos(a),.318*sin(a),-.98+.12*cos(a)),.022,lace,12)
    puffy(star(.075),.004,CHROME(),(0,-.3,.6),fat=.014)
def corset():
    m=satin("#f3a6c8",.05,rough=.33); r=CHROME(); prof=[(0,.42),(.2,.41),(.55,.30),(.8,.36),(1,.43)]
    dress(.62,-.52,prof,m,neck=lambda a:.11*math.exp(-((cos(a)-.42)/.24)**2)*(sin(a)<0)+.11*math.exp(-((cos(a)+.42)/.24)**2)*(sin(a)<0)-.05*(sin(a)>0),hemw=lambda a:-.24*front(a)**8,thick=.03)
    for k in (-70,-46,-24,24,46,70):
        a=math.radians(-90+k); pts=[]
        for i in range(13):
            t=i/12; q=lerp(t,prof)+.014; pts.append((q*cos(a),q*.66*sin(a)-(.05*front(a)**3*math.exp(-((t-.12)/.12)**2)),.62-1.14*t+(.10*(1-t)**4 if abs(k)<50 else 0)-(.2*front(a)**8*t**4)))
        tube(pts,.012,mat("#ffd6e8",.3))
    rib=mat("#ffffff",.25,Sheen_Weight=.6)
    for i in range(8):
        z=.47-i*.115; t=(.62-z)/1.14; y=-(lerp(t,prof)*.66)-.045-.04*math.exp(-((t-.12)/.12)**2); w=.075
        for s in (-1,1): ball((s*w,y+.004,z),.017,r,16)
        if i<7: 
            t2=(.62-(z-.115))/1.14; y2=-(lerp(t2,prof)*.66)-.045-.04*math.exp(-((t2-.12)/.12)**2)
            tube([(-w,y,z),(0,min(y,y2)-.015,z-.057),(w,y2,z-.115)],.009,rib); tube([(w,y,z),(0,min(y,y2)-.022,z-.057),(-w,y2,z-.115)],.009,rib)
    bow(rib,(0,-.34,-.4),.16,.012)
def bow(m,at,s,r):
    for k in (-1,1):
        tube([(at[0],at[1],at[2]),(at[0]+k*s*.6,at[1]-.02,at[2]+s*.5),(at[0]+k*s*1.15,at[1]-.02,at[2]+s*.2),(at[0]+k*s*.7,at[1]-.02,at[2]-s*.15),(at[0],at[1],at[2])],r,m); tube([(at[0],at[1],at[2]),(at[0]+k*s*.3,at[1]-.02,at[2]-s*.6),(at[0]+k*s*.42,at[1]-.02,at[2]-s*1.5)],r,m)
    ball((at[0],at[1]-.012,at[2]),r*1.9,m,16)
def pleat():
    m=mat("#8fb7f2",.55,Sheen_Weight=.5); wh=mat("#f7f4ff",.55,Sheen_Weight=.5); prof=[(0,.36),(.14,.40),(1,.66)]
    zig=lambda a:(abs(((a/(2*pi)*30)%1)-.5)*4-1)
    dress(.42,-.5,prof,m,fold=lambda t,a:.040*zig(a)*(.25+t),rows=22,ratio=.72,thick=.016)
    for z,tt in ((-.40,.90),(-.45,.95)):
        q=lerp(tt,prof); tube([((q+.040*zig(a)*(.25+tt)+.016)*cos(a),(q+.040*zig(a)*(.25+tt)+.016)*.72*sin(a),z) for a in A],.011,wh,True)
    dress(.50,.38,[(0,.355),(1,.372)],mat("#2a1a3e",.35),rows=3,ratio=.72,thick=.03)
    outline(soften(heart(.12,64),2),.018,CHROME(),(0,-.31,.43))
    tube([(-.31,-.16,.40),(-.24,-.30,.18),(-.1,-.36,.14),(.0,-.33,.40)],.011,CHROME())
def cargo():
    m=satin("#b9c2cf",.10,3,.3)
    for s in (-1,1):
        rings=[]
        for i in range(34):
            t=i/33; r=lerp(t,[(0,.215),(.25,.215),(.6,.23),(.93,.29),(1,.24)]); cx=s*lerp(t,[(0,.155),(.3,.2),(1,.27)]); z=.78-1.9*t
            rings.append([(cx+(r+.012*sin(5*a+t*14)*t+.018*sin(3*a+t*26)*max(0,t-.6)*2)*cos(a),(r*.9+.012*sin(7*a+t*18)*t)*sin(a),z+.03*sin(2*a)*(t>.9)) for a in A])
        loft(rings,m)
        for z,sz in ((-.12,.17),):
            bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; bpy.context.collection.objects.unlink(o); o.scale=(.07,.24,.3); o.location=(s*.445,-.02,z); add(o,m,True); b=o.modifiers.new("b","BEVEL"); b.width=.12; b.segments=4
            ball((s*.485,-.02,z+.09),.018,CHROME(),16)
        tube([(s*.28,-.2,-1.05),(s*.3,-.31,-1.12),(s*.34,-.33,-1.2)],.008,CHROME())
    dress(.92,.74,[(0,.345),(1,.365)],m,rows=4,ratio=.6,thick=.03)
    tube([(.35*cos(a),.225*sin(a)-.01,.84+.02*sin(a)) for a in A],.013,CHROME(),True); plate(star(.09),.008,CHROME(),.012,(0,-.25,.84))
def bubble():
    m=satin("#ff8fb3",.2,3.2,.22); dress(.86,.22,[(0,.36),(.25,.37),(1,.275)],m,neck=lambda a:.06*math.exp(-((abs(cos(a))-.42)/.22)**2)*(sin(a)<0),thick=.02,rows=16)
    dress(.24,-.72,[(0,.275),(.3,.50),(.62,.64),(.88,.56),(1,.40)],m,fold=lambda t,a:.028*sin(13*a+2*sin(3*a))*sin(pi*t)+.018*sin(29*a)*(1-t)**2,rows=34,ratio=.82)
    bow(satin("#ffd3e2",.05),(0,-.24,.24),.2,.03)
def bag():
    m=mat("#efe3ff",.22,Coat_Weight=1); import itertools
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; bpy.context.collection.objects.unlink(o); o.scale=(1.5,.36,.68); bpy.context.view_layer.update(); add(o,m); 
    b=o.modifiers.new("b","BEVEL"); b.width=.13; b.segments=8; o.location=(0,0,-.2)
    g=GEM("#f4eaff"); g2=GEM("#c8a2f5")
    for i in range(35):
        for j in range(8): 
            x=-.66+i*1.32/34+(.019 if j%2 else 0); z=-.45+j*.062
            if abs(x)<.68: ball((x,-.185,z),.0185,g2 if (i+j)%7==0 else g,8)
    tube([(-.66,0,.1),(-.6,0,.55),(-.25,0,.86),(.25,0,.86),(.6,0,.55),(.66,0,.1)],.045,m)
    for s in (-1,1): 
        plate(star(.085),.01,CHROME(),.015,(s*.66,-.06,.13))
    puffy(heart(.17),.012,CHROME("#ffc4e0"),(0,-.22,.14),fat=.03)
    for i in range(9): ball((.52+.012*sin(i*2),-.24,-.02-i*.05),.022,PEARL(),16)
    puffy(star(.11),.008,CHROME(),(.52,-.25,-.53),fat=.02)
def shades():
    f=mat("#ff5fa8",.12,Coat_Weight=1); l=mat("#ff9ccb",.03,0,Transmission_Weight=.82,Alpha=.62)
    for s in (-1,1):
        h=soften(heart(.47,96),3); outline(h,.052,f,(s*.52,-.1,0),s*.08); glass(h,l,(s*.52,-.1,0),s*.08)
        tube([(s*.93,-.04,.18),(s*1.0,.05,.2),(s*1.0,.7,.17),(s*.98,1.05,.06)],.032,f)
        for k in range(3): ball((s*(.93-.035*k),-.17+.004*k,.27+k*.045),.024,GEM(),8)
    tube([(-.13,-.1,.12),(0,-.12,.18),(.13,-.1,.12)],.035,f)
def fly(at,s,rot,c,edge):
    root=bpy.data.objects.new("r",None); bpy.context.collection.objects.link(root); root.parent=ROOT; root.location=at; root.rotation_euler=rot; root.scale=(s,)*3
    for k in (-1,1):
        up=[(0,0),(.12,.35),(.45,.72),(.85,.78),(.98,.5),(.8,.14),(.4,-.02)]; lo=[(0,-.02),(.4,-.06),(.68,-.25),(.62,-.6),(.38,-.72),(.14,-.4)]
        for q in (up,lo):
            dense=[]; n=len(q)
            for i in range(n):
                p0,p1,p2,p3=[Vector(q[(i+d)%n]) for d in (-1,0,1,2)]
                for j in range(10): u=j/10; dense.append(tuple(.5*((2*p1)+(p2-p0)*u+(2*p0-5*p1+4*p2-p3)*u*u+(3*p1-p0-3*p2+p3)*u**3)))
            for z,dp,m,sc in ((0,.02,c,1),(-.035,.012,edge,.62)):
                o=plate([(k*(x*sc+(1-sc)*.2),y*sc+(1-sc)*(.2 if q is up else -.14)) for x,y in dense],dp,m,.02,(0,z,0)); o.parent=root; o.rotation_euler=(pi/2,0,k*-.42)
        o=tube([(0,-.03,.3),(k*.1,-.06,.55),(k*.22,-.08,.66)],.014,CHROME()); o.parent=root
    for i in range(5): o=ball((0,-.05,.22-i*.11),.055-.006*i,GEM("#fff2fb"),16); o.parent=root
def clips():
    fly((-.42,0,.36),.62,(0,.35,.1),mat("#b99cf5",.12,.55,Coat_Weight=1),CHROME("#e6dcff")); fly((.42,-.1,.02),.7,(0,-.3,-.15),mat("#ff9ecb",.12,.55,Coat_Weight=1),CHROME("#ffe0ef")); fly((-.28,-.1,-.6),.55,(0,.15,.2),mat("#9fd2ff",.12,.55,Coat_Weight=1),CHROME("#e0f1ff"))
def choker():
    p=PEARL(); tilt=.42
    for row,r in ((0,.86),(1,.80)):
        n=46-row*3
        for i in range(n):
            a=2*pi*i/n; ball((r*cos(a),r*.8*sin(a),r*.8*sin(a)*tilt-row*.12+.25),.054,p,24)
    y=-.688; z=y*tilt+.25-.24
    for i in range(3): ball((0,y-.02,z-i*.06),.022,GEM(),8)
    puffy(star(.26),.014,CHROME(),(0,y-.04,z-.36),fat=.045); ball((0,y-.1,z-.36),.045,GEM("#ff9ecb"),10)
    for s in (-1,1): puffy(star(.09),.01,CHROME("#ffc4e0"),(s*.36,y+.06,z+.13),fat=.018)
def heartlace():
    c=CHROME(); pts=[]
    for i in range(61):
        t=i/60*2-1; pts.append((.82*sin(t*pi/2*.98)*(1-.12*(1-abs(t))),.05*abs(t),.95-1.05*(1-abs(t)**2.4)))
    for i,p in enumerate(pts):
        o=bpy.data.objects.new("k",LINK()); add_link(o,c,p,pts[min(i+1,60)],i)
    puffy(heart(.40),.03,CHROME("#f3d3ff"),(0,-.1,-.52),fat=.11); puffy(heart(.13),.01,CHROME("#ff9ecb"),(.27,-.12,-.2),(pi/2,-.3,0),fat=.03)
LM={}
def LINK():
    if "l" not in LM:
        bpy.ops.mesh.primitive_torus_add(major_radius=.036,minor_radius=.0095,major_segments=24,minor_segments=10); o=bpy.context.object; LM["l"]=o.data; bpy.data.objects.remove(o)
        for f in LM["l"].polygons: f.use_smooth=True
    return LM["l"]
def add_link(o,m,p,q,i):
    bpy.context.collection.objects.link(o); o.parent=ROOT
    if not o.data.materials: o.data.materials.append(m)
    d=Vector(q)-Vector(p); o.location=p; e=d.to_track_quat("X","Z") if d.length>0 else Vector((1,0,0)).to_track_quat("X","Z"); o.rotation_mode="QUATERNION"; o.rotation_quaternion=e@Euler((pi/2*(i%2)+.4,0,0)).to_quaternion(); o.scale=(1.25,.9,1)
def rings():
    def one(at,rot,m,top):
        r=bpy.data.objects.new("r",None); bpy.context.collection.objects.link(r); r.parent=ROOT; r.location=at; r.rotation_euler=rot
        o=tube([(.3*cos(a),0,.3*sin(a)) for a in A[::4]],.052,m,True); o.parent=r
        for q in top(): q.parent=r
    one((-.5,0,-.3),(0,-.25,.35),CHROME(),lambda:[puffy(heart(.27),.02,mat("#ff6fae",.08,Coat_Weight=1,Transmission_Weight=.25),(0,-.02,.46),fat=.09)])
    one((.48,.1,-.22),(0,.22,-.3),CHROME("#e7dcff"),lambda:[puffy(star(.3),.02,CHROME("#c6a5ff"),(0,-.02,.5),fat=.06)])
    one((0,-.25,.22),(0,.05,.1),CHROME("#ffe3c2"),lambda:[ball((0,0,.44),.17,PEARL(),32)]+[ball((.19*cos(a),-.02,.44+.19*sin(a)),.03,GEM(),8) for a in A[::8]])
def mules():
    for s in (-1,1):
        r=bpy.data.objects.new("r",None); bpy.context.collection.objects.link(r); r.parent=ROOT; r.location=(s*.40+.05,-s*.10,-.42); r.rotation_euler=(0,0,-1.05)
        m=mat("#ff9ccb",.1,Coat_Weight=1); inn=mat("#ffe3f0",.45)
        rise=lambda y: .02+.62*max(0,min(1,(y+.12)/.72))**1.6
        wid=lambda a:(.225-.05*sin(a))*cos(a)
        rr=[[(k*wid(a),k*.68*sin(a),z+rise(.68*sin(a))) for a in A] for z,k in ((-.02,.95),(.0,1),(.13,1),(.16,.97))]
        for q,l in enumerate(rr):
            if q<2: rr[q]=[(x,y,(-.2 if y<.22 else z-.0)) if y<.05 else (x,y,z+(-.2-z)*max(0,1-(y-.05)/.17)) for x,y,z in l]
        o=loft(rr,m,sub=1); o.parent=r
        for q,mm in ((rr[-1],inn),(rr[0],m)):
            n=96; me=bpy.data.meshes.new("c"); half=[(q[i],q[(48-i)%96]) for i in range(-23,25)]; vv=[p for ab in half for p in ab]; me.from_pydata(vv,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(half)-1)]); o=add(bpy.data.objects.new("c",me),mm); o.parent=r
        o=loft([[(q*.135*cos(a),.50+dy+q*.125*sin(a),z) for a in A] for z,q,dy in ((-.2,1.05,0),(.0,.95,.0),(.25,1.05,.0),(.54,1.35,-.02))],m); o.parent=r
        band=[[(1.03*wid(0)*cos(pi*j/24)*1.02,-.33+w,.16+rise(-.33+w)+.23*sin(pi*j/24)**.75-(.10 if j in(0,24) else 0)) for j in range(25)] for w in (-.17,-.09,0,.09,.17)]
        o=loft(band,mat("#ffd0e6",.12,Coat_Weight=1,Sheen_Weight=.3),close=False,thick=.03); o.parent=r
        o=puffy(heart(.13),.01,CHROME("#fff0f8"),(0,-.36,.44),(.25,0,0),fat=.04); o.parent=r
PIECES={"corset":("#f7bcd3",1.25,corset,1.55),"pleat":("#b9d3fb",1.0,pleat,1.62),"bag":("#c9aef5",1.0,bag,1.22),"shades":("#ffb3d3",.8,shades,1.18),"clips":("#cdb6fb",1.25,clips,1.22),"choker":("#f2b9cf",1.0,choker,1.3),"heartlace":("#b7c1ee",1.25,heartlace,1.28),"rings":("#f9b9d6",1.0,rings,1.5),"mules":("#f6a9ca",1.0,mules,1.42)}
for name in (NAMES.split(",") if NAMES!="all" else PIECES):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; BALLS={}; LM.clear()
    bg,ratio,make,size=PIECES[name]; ROOT=bpy.data.objects.new("root",None); S.collection.objects.link(ROOT); make(); ROOT.scale=(size,)*3; random.seed(name)
    keep=ROOT; ROOT=None
    wall=mat(bg,.9); me=bpy.data.meshes.new("w"); prof=[(-6,-1.75),(1.2,-1.75),(1.9,-1.6),(2.4,-1.1),(2.6,-.3),(2.6,8)]; me.from_pydata([(x,y,z) for y,z in prof for x in (-9,9)],[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(prof)-1)]); o=bpy.data.objects.new("w",me); S.collection.objects.link(o); me.materials.append(wall); q=o.modifiers.new("s","SUBSURF"); q.levels=q.render_levels=3
    for f in me.polygons: f.use_smooth=True
    def lamp(loc,e,s,col,look=(0,0,0)):
        l=bpy.data.lights.new("a","AREA"); l.energy=e; l.size=s; l.color=srgb(col)[:3]; o=bpy.data.objects.new("a",l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
    lamp((-3.4,-3.6,3.4),330,2.4,"#fff4ec"); lamp((3.8,-2.6,1.4),150,1.6,"#e6d4ff"); lamp((0,-1,4.6),130,1.2,"#ffe9f4"); lamp((3.4,.6,3.0),70,.8,"#ffb8dc",(0,0,0))
    w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; t=w.node_tree; c=t.nodes.new("ShaderNodeTexCoord"); g=t.nodes.new("ShaderNodeSeparateXYZ"); r=t.nodes.new("ShaderNodeValToRGB"); mm=t.nodes.new("ShaderNodeMapRange"); mm.inputs[1].default_value=-1; t.links.new(c.outputs["Generated"],g.inputs[0]); t.links.new(g.outputs["Z"],mm.inputs[0]); t.links.new(mm.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],t.nodes["Background"].inputs[0]); t.nodes["Background"].inputs[1].default_value=.62
    for i,(at,col) in enumerate(((0,"#3e2557"),(.38,"#b98fd8"),(.5,"#fff6fb"),(.56,"#5b3a7c"),(.75,"#f7cfe6"),(1,"#ffffff"))):
        e=r.color_ramp.elements[i] if i<2 else r.color_ramp.elements.new(at); e.position=at; e.color=srgb(col)
    cam=bpy.data.cameras.new("c"); cam.lens=85; co=bpy.data.objects.new("c",cam); S.collection.objects.link(co); co.location=(0,-7.6,.55); co.rotation_euler=(Vector((0,0,-.05))-co.location).to_track_quat("-Z","Y").to_euler(); S.camera=co; cam.sensor_fit="HORIZONTAL"; cam.sensor_width=36*(1.0 if ratio>=1.1 else 1.12)
    S.render.engine="BLENDER_EEVEE"; S.eevee.taa_render_samples=64 if not FR else 24; S.eevee.use_raytracing=True; S.view_settings.view_transform="Standard"; S.view_settings.exposure=-.62
    S.render.resolution_x=PX; S.render.resolution_y=int(PX*ratio)//2*2; S.render.image_settings.file_format="JPEG"; S.render.image_settings.quality=90
    for k in range(max(FR,1)):
        keep.rotation_euler=(0,0,-.38*cos(pi*k/(FR-1)) if FR else -.16); S.render.filepath=f"{OUT}/{name}"+(f"/{k:03d}" if FR else "")+".jpg"; bpy.ops.render.render(write_still=True)
    print("DONE",name,flush=True)
