from models import *
def emit(name,col,s):
    m=mat(name,tuple(c*.6 for c in col),.3); b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value=(*col,1); b.inputs["Emission Strength"].default_value=s; return m
def wood(name,a,c,rough=.32,coat=.45,grain=(9,9,.8),per_object=False):
    """Long streaks along one axis, warped a little."""
    m=mat(name,a,rough,0,coat); nt=m.node_tree; L=nt.links.new; N=nt.nodes.new
    tc=N("ShaderNodeTexCoord"); mp=N("ShaderNodeMapping"); mp.inputs["Scale"].default_value=grain; L(tc.outputs["Object"],mp.inputs["Vector"])
    if per_object:
        oi=N("ShaderNodeObjectInfo"); mu=N("ShaderNodeVectorMath"); mu.operation="SCALE"; mu.inputs[0].default_value=(37,91,53); L(oi.outputs["Random"],mu.inputs["Scale"]); L(mu.outputs[0],mp.inputs["Location"])
    n1=N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value=1.6; n1.inputs["Detail"].default_value=7; n1.inputs["Distortion"].default_value=.9; L(mp.outputs[0],n1.inputs["Vector"])
    r=N("ShaderNodeValToRGB"); e=r.color_ramp.elements; e[0].position,e[1].position=.36,.64; e[0].color=(*c,1); e[1].color=(*a,1)
    L(n1.outputs["Fac"],r.inputs["Fac"]); L(r.outputs["Color"],m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); return m
def theme(t):
    """w, b: the two armies; gw, gb: their trim; light, dark, frame, inlay, gapm: the board."""
    if t=="wood":
        brass=mat("brass",(.62,.42,.18),.35,1)
        return dict(w=wood("box",(.70,.43,.19),(.56,.31,.12)),b=wood("rose",(.105,.030,.016),(.040,.011,.007)),gw=wood("ring1",(.20,.075,.03),(.12,.04,.018)),gb=wood("ring2",(.62,.36,.15),(.50,.26,.10)),
          light=wood("maple",(.56,.36,.18),(.43,.25,.11),.36,.3,(7,.7,1),True),dark=wood("walnut",(.165,.070,.030),(.085,.034,.015),.36,.3,(7,.7,1),True),frame=wood("frame",(.115,.045,.020),(.055,.020,.010),.35,.4,(6,1.2,6)),inlay=brass,gap=.004,gapm=None)
    if t=="crimson":
        g=mat("gold",(.86,.55,.20),.22,1)
        return dict(w=mat("cream",(.90,.83,.72),.26,0,.6),b=mat("oxblood",(.150,.006,.014),.22,0,.9),gw=g,gb=g,
          light=mat("cr",(.58,.45,.33),.28,0,.4,(.72,.60,.47),scale=1.5),dark=mat("dk",(.030,.024,.026),.26,0,.45,(.095,.070,.070),scale=1.7),frame=mat("fr",(.012,.010,.011),.25,0,.6,(.030,.020,.020),scale=2),inlay=g,gap=.004,gapm=None)
    if t=="neon":
        c=(.02,.75,1.0); p=(1.0,.06,.55)
        return dict(w=mat("pearl",(.66,.72,.80),.24,0,.7),b=mat("night",(.018,.014,.034),.24,0,.8),gw=emit("cy",c,2.2),gb=emit("pk",p,2.4),
          light=mat("nl",(.105,.115,.185),.30,0,.4),dark=mat("nd",(.022,.024,.050),.28,0,.45),frame=mat("nf",(.010,.010,.020),.28,0,.6),inlay=emit("in",(.30,.12,1.0),1.6),gap=.013,gapm=emit("grid",(.12,.10,.55),.9))
def board2(T):
    g=T["gap"]
    for f in range(8):
        for r in range(8): box(f-4+g,f-3-g,r-4+g,r-3-g,-.1,0,T["light"] if (f+r)%2 else T["dark"],.012)
    box(-4,4,-4,4,-.12,-.012,T["gapm"] or T["frame"]); a,b=4.0,4.045; m=T["inlay"]
    box(-b,b,-b,-a,-.1,.012,m); box(-b,b,a,b,-.1,.012,m); box(-b,-a,-a,a,-.1,.012,m); box(a,b,-a,a,-.1,.012,m)
    a,b=4.045,4.42; m=T["frame"]
    box(-b,b,-b,-a,-.35,.03,m,.03); box(-b,b,a,b,-.35,.03,m,.03); box(-b,-a,-a,a,-.35,.03,m,.03); box(a,b,-a,a,-.35,.03,m,.03)
