"""Final pictures and slow turning loops for the shop."""
import sys,glob,os
from PIL import Image
src="E:/Bellevoix-Blender/y2k"; out=sys.argv[1]+"/app/static/img/y2k"; os.makedirs(out,exist_ok=True)
stills="gown gown2 slip slip2 bubble bubble2 lehenga lehenga2 maxi maxi2 corset corset2 tee parachute bomber pleat bag bag2 shades shades2 clips choker heartlace rings tiered disco disco2 anarkali anarkali2 tee2 bomber2 parachute2 pleat2 heartbag moonbag moonbag2 hoops tiara hairbow".split()
for n in stills:
    f=f"{src}/{n}.jpg"
    if not os.path.exists(f) or Image.open(f).width<900: print("waiting for",n); continue
    Image.open(f).save(f"{out}/{n}.jpg",quality=84,optimize=True,progressive=True)
for d in sorted(x for x in os.listdir(src) if os.path.isdir(f"{src}/{x}")):
    fr=[Image.open(f).convert("RGB") for f in sorted(glob.glob(f"{src}/{d}/*.jpg"))]
    if len(fr)<21: print("turn not ready",d,len(fr)); continue
    if os.path.exists(f"{out}/{d}.webp"): continue
    loop=fr[10:]+fr[-2:0:-1]+fr[:10]   # starts at the front, so it joins the still picture softly
    loop[0].save(f"{out}/{d}.webp",save_all=True,append_images=loop[1:],duration=75,loop=0,quality=58,method=2)
print({f:os.path.getsize(f"{out}/{f}")//1024 for f in sorted(os.listdir(out))})
