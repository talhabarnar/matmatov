import json,os,sys,numpy as np
from PIL import Image
W,H=664,688; g=json.load(open("raw/geo.json")); out="/mnt/user-data/outputs/set3d"; os.makedirs(out,exist_ok=True)
# board plate over a dark table with a soft glow and a soft contact shadow
import cv2
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); d=np.hypot((xx-332)/430,(yy-390)/400)
bg=np.array([24,22,20],np.float32)+np.clip(1-d,0,1)[...,None]*np.array([26,25,24],np.float32)
b=np.array(Image.open("raw/board.png")).astype(np.float32); a=b[...,3]/255
sh=cv2.GaussianBlur(np.roll(a,14,0),(0,0),16)[...,None]*.75
im=bg*(1-sh); im=im*(1-a[...,None])+b[...,:3]*a[...,None]
im+=np.random.default_rng(0).uniform(-.5,.5,im.shape)      # no banding in the glow
Image.fromarray(np.clip(im+.5,0,255).astype(np.uint8)).save(out+"/board.png")
items=[]; miss=0
def crop(img,x0,y0,x1,y1,key,feather=0):
    x0,y0,x1,y1=max(0,int(x0)),max(0,int(y0)),min(W,int(x1)),min(H,int(y1)); c=img[y0:y1,x0:x1].copy()
    if feather:
        h,w=c.shape[:2]; fx=np.minimum(np.arange(w)+1,np.arange(w)[::-1]+1)/feather; fy=np.minimum(np.arange(h)+1,np.arange(h)[::-1]+1)/feather
        c[...,3]=(c[...,3]*np.clip(np.minimum(fx[None],fy[:,None]),0,1)).astype(np.uint8); c[...,:3]=0
    ys,xs=np.where(c[...,3]>3); c=c[ys.min():ys.max()+1,xs.min():xs.max()+1]; items.append((key,c,x0+int(xs.min()),y0+int(ys.min())))
for k in "PNBRQK":
    for fp in range(2):
        for rm in range(4):
            for c in "swb":
                img=Image.open(f"raw/{c}{k}{fp}{rm}.png").convert("RGBA")
                if c=="s": img=img.resize((W,H),Image.BICUBIC)
                img=np.array(img); full=img
                for f in range(fp,8,2):
                    for r in range(rm,8,4):
                        x,y=g["base"][r][f]; ty=g["top"][r][f][1]; cs=g["corners"]; s=(cs[r][f+1][0]-cs[r][f][0]); v=cs[r][f][1]-cs[r+1][f][1]
                        img=full
                        if c+k=="bR" and (f,r) in ((7,7),(6,7),(7,6)):   # softer glare on the far corner rooks
                            fx=np.array(Image.open(f"raw/fix_R{f}{r}.png").convert("RGBA")); img=cv2.addWeighted(fx,.78,full,.22,0); img[...,3]=fx[...,3]
                        if c=="s": crop(img,x-.62*s,y-1.7*v,x+1.5*s,y+.6*v,f"s{k}{f}{r}",7)
                        else: crop(img,x-.95*s,ty-6,x+.95*s,y+.75*v,f"{c}{k}{f}{r}")
for k in "PNBRQK":
    for c in "wb":
        q=np.array(Image.open(f"raw/icon_{c}{k}.png").convert("RGBA")); q=cv2.copyMakeBorder(q,8,8,8,8,cv2.BORDER_CONSTANT)
        al=q[...,3].astype(np.float32); edge=cv2.GaussianBlur(cv2.dilate(al,np.ones((5,5))),(0,0),1.0)
        o=np.zeros_like(q); o[...,:3]=(176,150,112) if c=="b" else (70,58,44); o[...,3]=edge*.95
        w=(al/255)[...,None]; oa=o[...,3:]/255; ta=w+oa*(1-w); rgb=(q[...,:3]*w+o[...,:3]*oa*(1-w))/np.maximum(ta,1e-4)
        q=np.dstack([rgb,ta*255]).clip(0,255).astype(np.uint8)
        ys,xs=np.where(q[...,3]>3); q=q[ys.min():ys.max()+1,xs.min():xs.max()+1]; n=max(q.shape[:2]); p=np.zeros((n,n,4),np.uint8); p[:,(n-q.shape[1])//2:(n-q.shape[1])//2+q.shape[1]][n-q.shape[0]:]=q
        items.append((f"{c}{k}",p,None,None))
items.sort(key=lambda t:-t[1].shape[0]); AW=2048; x=y=h=0; pos={}
for i,(k,c,ox,oy) in enumerate(items):
    if x+c.shape[1]+1>AW: x=0; y+=h+1; h=0
    pos[i]=(x,y); x+=c.shape[1]+1; h=max(h,c.shape[0])
A=np.zeros((y+h,AW,4),np.uint8); sp={}; ic={}
for i,(k,c,ox,oy) in enumerate(items):
    x,y=pos[i]; hh,w=c.shape[:2]; A[y:y+hh,x:x+w]=c
    if ox is None: ic[k]=[x,y,w,hh]
    else: sp[k]=[x,y,w,hh,ox,oy]
Image.fromarray(A).save(out+"/atlas.png")
json.dump({"corners":g["corners"],"base":g["base"],"files":g["files"],"ranks":g["ranks"],"sprites":sp,"icons":ic},open(out+"/set3d.json","w"),separators=(",",":"))
print(len(sp),A.shape,[f"{os.path.getsize(out+'/'+f)/1e6:.1f}MB {f}" for f in os.listdir(out)])
