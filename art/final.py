from models import *; import json,os,time,sys
from bpy_extras.object_utils import world_to_camera_view as wv
os.makedirs("raw",exist_ok=True); N=64
cam=setup(N); M=mats(); board(M["g"]); bd=[o for o in S.objects if o.type=="MESH"]; bpy.context.view_layer.update()
def P(x,y,z=0):
    c=wv(S,cam,Vector((x,y,z))); return [c.x*W,(1-c.y)*H]
json.dump({"corners":[[P(x-4,y-4) for x in range(9)] for y in range(9)],
  "base":[[P(f-3.5,r-3.5) for f in range(8)] for r in range(8)],"top":[[P(f-3.5,r-3.5,2.0) for f in range(8)] for r in range(8)],
  "files":[P(f-3.5,-4.235,.03) for f in range(8)],"ranks":[P(-4.235,r-3.5,.03) for r in range(8)]},open("raw/geo.json","w"))
S.cycles.samples=128
lt=[o for o in S.objects if o.type=="LIGHT"][1]; lt.visible_glossy=False
render(os.path.abspath("raw/board.png"),True); lt.visible_glossy=True; S.cycles.samples=N
pl=box(-9,9,-9,9,-.001,0,mat("pl",(.3,.3,.3),.6)); pl.is_shadow_catcher=True; pl.hide_render=True
t=time.time()
for k in "PNBRQK":
    mesh_={c:make(k,M[c],M["g"]) for c in "wb"}
    for fp in range(2):
        for rm in range(4):
            os_=[put(mesh_["w"],f-3.5,r-3.5,k) for f in range(fp,8,2) for r in range(rm,8,4)]
            for c in "wb":
                for o in os_: o.data=mesh_[c]; o.visible_camera=True
                for o in bd: o.hide_render=False; o.visible_camera=False
                pl.hide_render=True; render(os.path.abspath(f"raw/{c}{k}{fp}{rm}.png"),True)
            for o in os_: o.visible_camera=False
            for o in bd: o.hide_render=True
            pl.hide_render=False; S.render.resolution_percentage=50; render(os.path.abspath(f"raw/s{k}{fp}{rm}.png"),True); S.render.resolution_percentage=100
            for o in os_: bpy.data.objects.remove(o)
            print("DONE",k,fp,rm,round(time.time()-t),flush=True)
# icons for the side panel and the promotion box
for o in bd: o.hide_render=True
pl.hide_render=True; S.render.resolution_x=S.render.resolution_y=128
for k in "PNBRQK":
    for c in "wb":
        o=put(make(k,M[c],M["g"]),0,0,k); h={"P":.95,"R":1.12,"N":1.16,"B":1.4,"Q":1.45,"K":1.8}[k]
        tt=Vector((0,0,h/2-.02)); el=math.radians(16); cam.location=tt+Vector((0,-9*math.cos(el),9*math.sin(el))); cam.rotation_euler=(tt-cam.location).to_track_quat("-Z","Y").to_euler(); cam.data.angle=math.radians(12.6)
        render(os.path.abspath(f"raw/icon_{c}{k}.png"),True); bpy.data.objects.remove(o)
print("ALL",round(time.time()-t))
