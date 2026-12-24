import bpy, math, numpy as np
from mathutils import Vector
W,H=664,688
S=bpy.context.scene

def mat(name,col,rough=.3,metal=0,coat=0,noise=None,bump=0,scale=3):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=rough
    b.inputs["Metallic"].default_value=metal; b.inputs["Coat Weight"].default_value=coat; b.inputs["Coat Roughness"].default_value=.08
    if noise:
        tc=nt.nodes.new("ShaderNodeTexCoord"); n=nt.nodes.new("ShaderNodeTexNoise"); r=nt.nodes.new("ShaderNodeValToRGB")
        n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=8; n.inputs["Distortion"].default_value=1.6
        r.color_ramp.elements[0].position=.38; r.color_ramp.elements[1].position=.66
        r.color_ramp.elements[0].color=(*col,1); r.color_ramp.elements[1].color=(*noise,1)
        nt.links.new(tc.outputs["Object"],n.inputs["Vector"]); nt.links.new(n.outputs["Fac"],r.inputs["Fac"]); nt.links.new(r.outputs["Color"],b.inputs["Base Color"])
    return m

def mesh(name,v,f,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); me.update()
    if smooth: me.polygons.foreach_set("use_smooth",[True]*len(me.polygons))
    return me

def spline(pts,n=10,clamp=True):
    """Catmull-Rom through points; a point with a third value 1 is a sharp corner."""
    out=[]; segs=[]; cur=[pts[0]]
    for p in pts[1:]:
        cur.append(p)
        if len(p)>2: segs.append(cur); cur=[p]
    if len(cur)>1: segs.append(cur)
    for s in segs:
        q=np.array([p[:2] for p in s],float); q=np.vstack([2*q[0]-q[1],q,2*q[-1]-q[-2]])
        for i in range(1,len(q)-2):
            for t in np.linspace(0,1,n,endpoint=False):
                a,b,c,d=q[i-1:i+3]; out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
        out.append(q[-2])
    o=np.array(out)
    if clamp: o[:,0]=np.maximum(o[:,0],0)
    return o

def lathe(name,pts,seg=96,n=10):
    p=spline(pts,n); a=np.linspace(0,2*np.pi,seg,endpoint=False); k=len(p)
    v=[(r*math.cos(t),r*math.sin(t),z) for r,z in p for t in a]
    f=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(k-1) for j in range(seg)]
    return mesh(name,v,f)

def ring(r,z,t,seg=96,sq=1.0):
    A=np.linspace(0,2*np.pi,seg,endpoint=False); B=np.linspace(0,2*np.pi,20,endpoint=False); m=len(B)
    v=[((r+t*math.cos(b))*math.cos(a),(r+t*math.cos(b))*math.sin(a),z+t*sq*math.sin(b)) for a in A for b in B]
    f=[(i*m+j,((i+1)%seg)*m+j,((i+1)%seg)*m+(j+1)%m,i*m+(j+1)%m) for i in range(seg) for j in range(m)]
    return mesh("ring",v,f)

def ball(r,x,y,z,sz=1):
    p=[(r*math.sin(t),-r*math.cos(t)) for t in np.linspace(0,math.pi,24)]; me=lathe("ball",p,40,1)
    me.transform(__import__("mathutils").Matrix.Translation((x,y,z))@__import__("mathutils").Matrix.Diagonal((1,1,sz,1))); return me

def sdf_mesh(fn,lo,hi,res):
    from skimage.measure import marching_cubes
    ax=[np.linspace(l,h,int((h-l)/res)) for l,h in zip(lo,hi)]
    X,Y,Z=np.meshgrid(*ax,indexing="ij"); D=fn(X,Y,Z)
    v,f,_,_=marching_cubes(D,0,spacing=[a[1]-a[0] for a in ax]); v+=np.array(lo); return v,f

BASE=lambda r:[(0,0),(r,0,1),(r,.05),(r*.985,.085,1),(r*.90,.10,1),(r*.86,.14),(r*.70,.185)]

def body(kind):
    """[(mesh, is_gold)]"""
    if kind=="P":
        return [(lathe("p",BASE(.31)+[(.135,.30),(.095,.44),(.105,.545),(.19,.575,1),(.19,.60,1),(.09,.615),(.09,.625)]),0),
                (ring(.245,.165,.022),1),(ball(.165,0,0,.755),0),(ring(.12,.612,.020),1)]
    if kind=="B":
        # pointed head with a slanted cut
        r=lathe("b",BASE(.345)+[(.155,.34),(.105,.60),(.11,.78),(.20,.815,1),(.20,.842,1),(.10,.865,1)]),0
        def f(X,Y,Z):
            R=np.sqrt(X*X+Y*Y); t=np.clip((Z-.85)/.47,0,1); prof=.182*np.sin(np.pi*t**.72)**.78
            d=R-prof; d=np.where((Z<.85)|(Z>1.32),.05+R,d)
            n=((X*-.62)+(Z-1.17)*.78); cut=np.maximum(np.abs(n)-.017,-(X*.78+(Z-1.17)*.62)-.02)
            return np.maximum(d,-cut)
        v,g=sdf_mesh(f,(-.24,-.24,.84),(.24,.24,1.36),.0065)
        return [r,(mesh("bh",v,g),0),(ring(.27,.165,.024),1),(ring(.135,.862,.022),1),(ball(.045,0,0,1.335),1)]
    if kind=="R":
        def f(X,Y,Z):
            R=np.sqrt(X*X+Y*Y); d=np.maximum(np.maximum(R-.245,.86-Z),Z-1.10); d=np.maximum(d,-np.maximum(R-.155,1.0-Z))
            a=np.arctan2(Y,X)+np.pi/6; w=np.abs(((a/(np.pi/3))%1)-.5)*(np.pi/3)*R
            return np.maximum(d,-np.maximum(w-.036,1.005-Z))
        v,g=sdf_mesh(f,(-.27,-.27,.84),(.27,.27,1.12),.0065)
        return [(lathe("r",BASE(.345)+[(.215,.30),(.172,.50),(.172,.72),(.235,.83,1),(.245,.862,1),(0,.862)]),0),(mesh("rh",v,g),0),
                (ring(.27,.165,.024),1),(ring(.192,.765,.020),1)]
    if kind in "QK":
        h=1.0 if kind=="Q" else 1.10
        out=[(lathe("q",BASE(.37)+[(.17,.36),(.115,.68*h),(.12,.87*h),(.215,.905*h,1),(.215,.935*h,1),(.115,.96*h,1),(.125,1.02*h),(.205,1.25*h,1)]+
             ([(.17,1.235*h,1),(.10,1.29*h),(0,1.32*h)] if kind=="Q" else [(.21,1.275*h,1),(.15,1.325*h),(0,1.36*h)])),0),
             (ring(.29,.165,.026),1),(ring(.148,.957*h,.024),1)]
        if kind=="Q":
            for i in range(9):
                a=2*math.pi*i/9; out.append((ball(.036,.196*math.cos(a),.196*math.sin(a),1.285*h),1))
            out.append((ball(.062,0,0,1.375*h),1))
        else:
            out.append((ring(.205,1.262*h,.021),1)); z=1.36*h
            def f(X,Y,Z):   # flared cross
                U=np.abs(X); V=np.abs(Z-(z+.155)); arm1=np.maximum(U-(.030+.32*np.maximum(V-.01,0)),V-.155); arm2=np.maximum(V-(.030+.32*np.maximum(U-.01,0)),U-.145)
                return np.maximum(np.minimum(arm1,arm2),np.abs(Y)-.042)
            v,g=sdf_mesh(f,(-.17,-.06,z-.02),(.17,.06,z+.33),.0045); m=mesh("cross",v,g); out.append((m,1))
        return out
    if kind=="N":
        import cv2
        # side view, head looking to -x; x,z in board squares
        o=spline([(.215,.235,1),(.235,.42),(.225,.62),(.165,.84),(.075,.985),(.045,1.13,1),(-.015,1.02,1),(-.085,.965),(-.165,.875),(-.245,.745),
                  (-.300,.655),(-.305,.585),(-.262,.545),(-.205,.548),(-.165,.585),(-.095,.605),(-.050,.592),(-.075,.50),(-.135,.40),(-.175,.31),(-.185,.235,1),(.215,.235,1)],12,False)
        q=.0045; x0,z0=-.36,.18; nx,nz=int(.68/q),int(1.02/q); im=np.zeros((nz,nx),np.uint8)
        cv2.fillPoly(im,[np.round((o-[x0,z0])/q*16).astype(np.int32)],255,cv2.LINE_8,4)
        dist=cv2.distanceTransform(im,cv2.DIST_L2,5)*q-cv2.distanceTransform(255-im,cv2.DIST_L2,5)*q
        dist=cv2.GaussianBlur(dist.astype(np.float32),(0,0),1.6)
        xs=x0+np.arange(nx)*q; zs=z0+np.arange(nz)*q; X,Z=np.meshgrid(xs,zs)
        # half thickness: neck wide, muzzle and ears narrow
        top=np.clip((Z-.25)/.80,0,1); mz=np.clip((-X-.06)/.22,0,1)*(Z>.5)
        T=.185-.075*top-.030*mz; e=np.clip(dist/.105,0,1); T=T*np.sqrt(np.clip(1-(1-e)**2,0,1))
        def dent(cx,cz,r,a): return a*np.exp(-((X-cx)**2+(Z-cz)**2)/(r*r))
        T+=-dent(-.105,.845,.026,.028)+dent(-.105,.845,.011,.026)+dent(-.09,.885,.035,.010)   # eye and brow
        T+=-dent(-.268,.640,.017,.022)+dent(-.03,.71,.075,.016)                                # nostril, cheek
        c=np.array([(.0+.0,1.00),(.07,.86),(.115,.70),(.125,.50),(.10,.30)]); cs=spline([tuple(p) for p in c],20,False)
        dm=np.min([np.hypot(X-a,Z-b) for a,b in cs],0); side=X>np.interp(Z,cs[::-1,1],cs[::-1,0])
        T-=.018*np.exp(-(dm/.010)**2)                                                           # edge of the mane
        wave=np.sin((Z*1.0+X*1.15)*2*np.pi/.082); T+=np.where(side,.0085*wave,0)*np.clip(dm/.02,0,1)
        T+=-.012*np.exp(-(np.abs((Z-.592)-(X+.22)*-.10)/.007)**2)*(X<-.215)                     # mouth
        T=cv2.GaussianBlur(T.astype(np.float32),(0,0),1.3); T=np.where(dist<=0,np.minimum(T,0)+dist,T)
        ys=np.arange(-.215,.215,q*1.4); D=(np.abs(ys)[None,None,:]-T[:,:,None])*.5
        from skimage.measure import marching_cubes
        v,g,_,_=marching_cubes(D.astype(np.float32),0,spacing=(q,q,ys[1]-ys[0])); v=np.c_[v[:,1]+x0,v[:,2]+ys[0],v[:,0]+z0]
        me=mesh("horse",v,g)
        return [(lathe("n",BASE(.345)+[(.235,.225),(.225,.25,1),(0,.255)]),0),(me,0),(ring(.27,.165,.024),1)]

def make(kind,m,gold):
    """All parts joined in one mesh datablock with two materials."""
    import bmesh
    bm=bmesh.new()
    for me,g in body(kind):
        n=len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for f in bm.faces[n:]: f.material_index=g; f.smooth=True
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=bpy.data.meshes.new(kind); bm.to_mesh(me); me.materials.append(m); me.materials.append(gold)
    me.set_sharp_from_angle(angle=math.radians(38)); return me

def put(me,x,y,kind):
    o=bpy.data.objects.new(me.name,me); o.location=(x,y,0)
    if kind=="N": o.rotation_euler[2]=math.radians(-24)
    if kind=="B": o.rotation_euler[2]=math.radians(-60)
    S.collection.objects.link(o); return o

def setup(samples=64):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    S.render.engine="CYCLES"; S.cycles.device="CPU"; S.cycles.samples=samples; S.cycles.use_denoising=True
    S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.03; S.cycles.max_bounces=5
    S.render.resolution_x,S.render.resolution_y=W,H; S.render.threads_mode="AUTO"; S.render.use_persistent_data=True
    S.view_settings.view_transform="Standard"; S.view_settings.look="None"
    S.render.image_settings.file_format="PNG"; S.render.image_settings.color_mode="RGBA"; S.render.image_settings.compression=15
    S.render.filter_size=1.2
    w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.50,.56,.66,1); w.node_tree.nodes["Background"].inputs[1].default_value=.26
    def area(loc,tgt,size,power,col):
        l=bpy.data.lights.new("a","AREA"); l.shape="RECTANGLE"; l.size,l.size_y=size; l.energy=power; l.color=col
        o=bpy.data.objects.new("a",l); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); S.collection.objects.link(o)
    area((-8,-5,11),(0,0,0),(5,5),1500,(1,.93,.82))
    area((7,9,7),(0,0,.5),(9,3),700,(.72,.84,1))
    area((9,-6,5),(0,0,.5),(3,6),260,(1,.9,.78))
    cd=bpy.data.cameras.new("c"); cam=bpy.data.objects.new("c",cd); S.collection.objects.link(cam); S.camera=cam
    el=math.radians(51); d=21.5; t=Vector((0,.13,.30)); cam.location=t+Vector((0,-d*math.cos(el),d*math.sin(el)))
    cam.rotation_euler=(t-cam.location).to_track_quat("-Z","Y").to_euler(); cd.sensor_fit="HORIZONTAL"; cd.angle=math.radians(26.3)
    return cam

def mats():
    return dict(w=mat("ivory",(.90,.82,.68),.26,0,.6), b=mat("obsidian",(.016,.018,.026),.22,0,.8), g=mat("gold",(.86,.55,.20),.22,1))

def box(x0,x1,y0,y1,z0,z1,m,bev=.0):
    v=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
    me=mesh("box",v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],False); me.materials.append(m)
    o=bpy.data.objects.new("box",me); S.collection.objects.link(o)
    if bev: b=o.modifiers.new("b","BEVEL"); b.width=bev; b.segments=4
    return o

def board(gold):
    light=mat("light",(.40,.265,.145),.32,0,.35,(.50,.35,.205),scale=1.3); dark=mat("dark",(.018,.085,.098),.28,0,.45,(.040,.140,.150),scale=1.3)
    wood=mat("wood",(.040,.020,.012),.35,0,.5,(.085,.040,.022),scale=2)
    for f in range(8):
        for r in range(8): box(f-3.996,f-3.004,r-3.996,r-3.004,-.1,0,light if (f+r)%2 else dark,.012)
    box(-4,4,-4,4,-.12,-.012,wood)
    for a,b in((4.0,4.045),):
        box(-b,b,-b,-a,-.1,.012,gold); box(-b,b,a,b,-.1,.012,gold); box(-b,-a,-a,a,-.1,.012,gold); box(a,b,-a,a,-.1,.012,gold)
    a,b=4.045,4.42
    box(-b,b,-b,-a,-.35,.03,wood,.03); box(-b,b,a,b,-.35,.03,wood,.03); box(-b,-a,-a,a,-.35,.03,wood,.03); box(a,b,-a,a,-.35,.03,wood,.03)

def render(path,transparent):
    S.render.film_transparent=transparent; S.render.filepath=path; bpy.ops.render.render(write_still=True)
