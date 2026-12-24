#!/usr/bin/env python3
"""Puts the web game into one file, ../index.html.

Run:  pip install pillow && python3 build.py
"""
import base64, json, os, io
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__)))
U="../desktop/"; R=lambda p:open(p,encoding="utf-8").read()
def uri(p,mime): return f"data:{mime};base64,"+base64.b64encode(open(p,"rb").read()).decode()
A={}
for t in ("teal","wood","crimson","neon"):
    d=json.load(open(f"assets/{t}.json")); d["corners"]=[[[round(v,2) for v in p] for p in r] for r in d["corners"]]
    A[t]={"atlas":uri(f"assets/{t}_atlas.webp","image/webp"),"board":uri(f"assets/{t}_board.webp","image/webp"),"data":d}
A["shadows"]={"img":uri("assets/shadows.webp","image/webp"),"at":json.load(open("assets/shadows.json"))}
A["classic"]={c+k:uri(U+f"pieces/{c}{k}.png","image/png") for c in "wb" for k in "PNBRQK"}
T={}
for n in sorted(os.listdir(U+"set3d/thumbs")):
    b=io.BytesIO(); Image.open(U+"set3d/thumbs/"+n).convert("RGB").save(b,"WEBP",quality=82); T[n[:-4]]="data:image/webp;base64,"+base64.b64encode(b.getvalue()).decode()
loader=R("vendor/stockfish.js/stockfish.wasm.js"); a="{locateFile:function(e){return e}"; assert loader.count(a)==1
loader=loader.replace(a,"{wasmBinary:self.engineWasm,locateFile:function(e){return e}")
s=lambda t,x="":f"<script{x}>\n{t}\n</script>\n"
scripts=(s(base64.b64encode(open("vendor/stockfish.js/stockfish.wasm","rb").read()).decode(),' id="sf-wasm" type="text/plain"')+s(loader,' id="sf-loader" type="text/plain"')+s(R("vendor/stockfish.js/stockfish.js"),' id="sf-plain" type="text/plain"')
 +s("const ASSETS="+json.dumps(A,separators=(",",":"))+";\nconst THUMBS="+json.dumps(T)+";")
 +"".join(s(R(p)) for p in ("assets/games.js","assets/coach_lines.js","src/chess.js","src/coach.js","src/board.js","src/engine.js","src/voice.js","src/app.js")))
h=R("src/index.html").replace("%FONT%",uri("vendor/marcellus/marcellus-latin-400-normal.woff2","font/woff2")).replace("%SCRIPTS%",scripts)
open("../index.html","w",encoding="utf-8").write(h); print(round(len(h.encode())/1e6,1),"MB")
