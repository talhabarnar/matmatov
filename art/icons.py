from themes import *; import os,sys
for th in ("teal","wood","crimson","neon"):
    cam=setup(96); m=mats() if th=="teal" else None; T=dict(w=m["w"],b=m["b"],gw=m["g"],gb=m["g"]) if m else theme(th)
    S.render.resolution_x=S.render.resolution_y=200; os.makedirs("raw_"+th,exist_ok=True)
    for k in "PNBRQK":
        for c in "wb":
            o=put(make(k,T[c],T["g"+c]),0,0,k); h={"P":.95,"R":1.12,"N":1.16,"B":1.4,"Q":1.45,"K":1.85}[k]
            tt=Vector((0,0,h/2-.02)); el=math.radians(16); cam.location=tt+Vector((0,-9*math.cos(el),9*math.sin(el))); cam.rotation_euler=(tt-cam.location).to_track_quat("-Z","Y").to_euler(); cam.data.angle=2*math.atan((h*.5+.16)/9)
            render(os.path.abspath(f"raw_{th}/icon_{c}{k}.png"),True); bpy.data.objects.remove(o)
