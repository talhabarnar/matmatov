from themes import *; import os,sys,time
th=sys.argv[1]; R=os.path.abspath("raw_"+th); os.makedirs(R,exist_ok=True); N=64
cam=setup(N); T=theme(th); board2(T); bd=[o for o in S.objects if o.type=="MESH"]; rim=[o for o in S.objects if o.type=="LIGHT"][1]
rim.visible_glossy=False; S.cycles.samples=128; render(R+"/board.png",True); S.cycles.samples=N
for o in bd: o.visible_camera=False
t=time.time()
for k in "PNBRQK":
    D={c:make(k,T[c],T["g"+c]) for c in "wb"}; rim.visible_glossy=k!="R"
    for fp in range(2):
        for rp in range(2):       # every second file and rank: no overlap on screen
            P_=[put(D["w"],f-3.5,r-3.5,k) for f in range(fp,8,2) for r in range(rp,8,2)]
            for c in "wb":
                for o in P_: o.data=D[c]
                render(f"{R}/{c}{k}{fp}{rp}.png",True)
            for o in P_: bpy.data.objects.remove(o)
            print("DONE",th,k,fp,rp,round(time.time()-t),flush=True)
