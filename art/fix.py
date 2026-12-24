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
lt.visible_glossy=True; S.cycles.samples=N

lt.visible_glossy=False
for o in bd: o.visible_camera=False
for k in "PNBRQK":
    me=make(k,M["b"],M["g"])
    for sq in ((7,7),(6,7),(7,6)):
        o=put(me,sq[0]-3.5,sq[1]-3.5,k); render(os.path.abspath(f"raw/fix_{k}{sq[0]}{sq[1]}.png"),True); bpy.data.objects.remove(o)
