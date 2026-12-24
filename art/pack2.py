import json,os,sys,numpy as np,cv2
from PIL import Image
W,H=664,688; g=json.load(open("raw/geo.json")); base,top,cs=g["base"],g["top"],g["corners"]
rd=lambda p:np.array(Image.open(p).convert("RGBA"))
OUT="/mnt/user-data/outputs/set3d"
LINE={"teal":((70,58,44),(176,150,112)),"wood":((74,40,18),(190,140,92)),"crimson":((84,66,52),(205,160,120)),"neon":((20,70,95),(130,60,120))}
def plate(img,neon):
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32); d=np.hypot((xx-332)/430,(yy-390)/400)
    tint=np.array([22,18,44] if neon else [26,25,24],np.float32); bg=np.array([24,22,20],np.float32)+np.clip(1-d,0,1)[...,None]*tint
    b=img.astype(np.float32); a=b[...,3]/255; sh=cv2.GaussianBlur(np.roll(a,14,0),(0,0),16)[...,None]*.75
    im=bg*(1-sh); im=im*(1-a[...,None])+b[...,:3]*a[...,None]
    if neon:
        br=np.where(im.max(2,keepdims=True)>150,im,0); im=im+cv2.GaussianBlur(br,(0,0),7)*.55
    im+=np.random.default_rng(0).uniform(-.5,.5,im.shape); return np.clip(im+.5,0,255).astype(np.uint8)
def tight(c,x0=0,y0=0):
    ys,xs=np.where(c[...,3]>3); return c[ys.min():ys.max()+1,xs.min():xs.max()+1],x0+int(xs.min()),y0+int(ys.min())
def shadow(img,f,r):
    x,y=base[r][f]; s=cs[r][f+1][0]-cs[r][f][0]; v=cs[r][f][1]-cs[r+1][f][1]
    x0,y0,x1,y1=[int(t) for t in (max(0,x-.62*s),max(0,y-1.7*v),min(W,x+1.5*s),min(H,y+.6*v))]; c=img[y0:y1,x0:x1].copy(); h,w=c.shape[:2]
    fx=np.minimum(np.arange(w)+1,np.arange(w)[::-1]+1)/7; fy=np.minimum(np.arange(h)+1,np.arange(h)[::-1]+1)/7
    c[...,3]=(c[...,3]*np.clip(np.minimum(fx[None],fy[:,None]),0,1)).astype(np.uint8); c[...,:3]=0; return tight(c,x0,y0)
def lone(img,f,r,glow):
    """The one piece standing on (f, r), cut out of a picture that shows several."""
    n,lab=cv2.connectedComponents((img[...,3]>3).astype(np.uint8)); x,y=[int(t) for t in base[r][f]]; i=lab[y,x]; assert i,(f,r)
    c=img.copy(); c[lab!=i]=0
    if glow:
        rgb=c[...,:3].astype(np.float32); sat=(rgb.max(2)-rgb.min(2))*(rgb.max(2)>170); m=np.clip((sat-110)/60,0,1)*(c[...,3]/255)
        hue=(rgb*m[...,None]).sum((0,1))/max(m.sum(),1); h=np.clip(cv2.GaussianBlur(m.astype(np.float32),(0,0),5)*1.1,0,.55); a=c[...,3:]/255.; ha=h[...,None]; ta=a+ha*(1-a)
        col=(rgb*a+hue*ha*(1-a))/np.maximum(ta,1e-4); col=col+hue*ha*a*.35; c=np.dstack([col,ta*255]).clip(0,255).astype(np.uint8)
    return tight(c)
for th in sys.argv[1:]:
    neon=th=="neon"; items=[]; R="raw" if th=="teal" else "raw_"+th; out=f"{OUT}/{th}"; os.makedirs(out,exist_ok=True)
    Image.fromarray(plate(rd(R+"/board.png"),neon)).save(out+"/board.png")
    for k in "PNBRQK":
        im={c:{} for c in "wbs"}
        for f in range(8):
            for r in range(8):
                n=f"{f%2}{r%4}"
                if n not in im["s"]: im["s"][n]=np.array(Image.open(f"raw/s{k}{n}.png").convert("RGBA").resize((W,H),Image.BICUBIC))
                items.append((f"s{k}{f}{r}",*shadow(im["s"][n],f,r)))
                n2=n if th=="teal" else n+"_4" if k in "QK" else f"{f%2}{r%2}"
                for c in "wb":
                    if n2 not in im[c]: im[c][n2]=rd(f"{R}/{c}{k}{n2}.png")
                    q=im[c][n2]
                    if th=="teal" and c+k=="bR" and (f,r) in ((7,7),(6,7),(7,6)):
                        fx=rd(f"raw/fix_R{f}{r}.png"); q=cv2.addWeighted(fx,.78,q,.22,0); q[...,3]=fx[...,3]
                    items.append((f"{c}{k}{f}{r}",*lone(q,f,r,neon)))
        for c in "wb":
            q=cv2.copyMakeBorder(rd(f"raw_{th}/icon_{c}{k}.png"),8,8,8,8,cv2.BORDER_CONSTANT); al=q[...,3].astype(np.float32)
            e=cv2.GaussianBlur(cv2.dilate(al,np.ones((5,5))),(0,0),1.0)*.95/255; w=(al/255)[...,None]; oa=e[...,None]; ta=w+oa*(1-w)
            q=np.dstack([(q[...,:3]*w+np.array(LINE[th][c=="b"],np.float32)*oa*(1-w))/np.maximum(ta,1e-4),ta*255]).clip(0,255).astype(np.uint8)
            q,_,_=tight(q); n=max(q.shape[:2]); p=np.zeros((n,n,4),np.uint8); o=(n-q.shape[1])//2; p[n-q.shape[0]:,o:o+q.shape[1]]=q; items.append((c+k,p,None,None))
    items.sort(key=lambda t:-t[1].shape[0]); AW=2048; x=y=h=0; pos=[]
    for _,c,_,_ in items:
        if x+c.shape[1]+1>AW: x=0; y+=h+1; h=0
        pos.append((x,y)); x+=c.shape[1]+1; h=max(h,c.shape[0])
    A=np.zeros((y+h,AW,4),np.uint8); sp={}; ic={}
    for (k,c,ox,oy),(x,y) in zip(items,pos):
        hh,w=c.shape[:2]; A[y:y+hh,x:x+w]=c
        if ox is None: ic[k]=[x,y,w,hh]
        else: sp[k]=[x,y,w,hh,ox,oy]
    Image.fromarray(A).save(out+"/atlas.png")
    json.dump({"corners":cs,"base":base,"files":g["files"],"ranks":g["ranks"],"sprites":sp,"icons":ic},open(out+"/set3d.json","w"),separators=(",",":"))
    print(th,len(sp),A.shape,round(os.path.getsize(out+"/atlas.png")/1e6,1),"MB")
