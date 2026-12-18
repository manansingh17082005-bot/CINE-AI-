#!/usr/bin/env python3
"""Local-only CINE AI bridge that launches Blender renders."""
import json, os, shutil, subprocess, threading, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent
JOBS=ROOT/"jobs"; JOBS.mkdir(exist_ok=True)
PORT=int(os.environ.get("CINE_BRIDGE_PORT","8765"))
ALLOWED={"https://manansingh17082005-bot.github.io","http://localhost:8000","http://127.0.0.1:8000","null"}
LOCK=threading.Lock(); STATE={}
def blender_exe():
    configured=os.environ.get("BLENDER_EXE")
    candidates=[configured,r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe","blender"]
    for item in candidates:
        if not item: continue
        found=shutil.which(item) if item=="blender" else item
        if found and (item=="blender" or Path(found).is_file()): return str(found)
    return None
def update(job,**kw):
    with LOCK: STATE.setdefault(job,{}).update(kw)
def worker(job,payload):
    folder=JOBS/job; folder.mkdir(parents=True,exist_ok=True)
    inp=folder/"storyboard.json"; out=folder/"cine_ai_film.mp4"
    inp.write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8")
    exe=blender_exe()
    if not exe: update(job,status="error",message="Blender not found. Set BLENDER_EXE to your blender.exe path."); return
    cmd=[exe,"-b","--python",str(ROOT/"blender_render.py"),"--",str(inp),str(out)]
    update(job,status="rendering",progress=1,message="Starting Blender.")
    try:
        proc=subprocess.Popen(cmd,cwd=str(folder),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
        log=folder/"blender.log"
        with log.open("w",encoding="utf-8") as f:
            for line in proc.stdout:
                f.write(line); f.flush()
                if "CINE_PROGRESS " in line:
                    try: update(job,progress=min(95,int(line.split("CINE_PROGRESS ",1)[1])),message="Rendering cartoon scenes in Blender…")
                    except ValueError: pass
        code=proc.wait()
        if code==0 and out.exists() and out.stat().st_size>1000:
            update(job,status="done",progress=100,message="Blender video is ready.",video="/jobs/"+job+"/video")
        else:
            tail=log.read_text(encoding="utf-8",errors="replace")[-3000:] if log.exists() else "No Blender log."
            update(job,status="error",message="Blender render failed. See render log.",log=tail)
    except Exception as e: update(job,status="error",message=str(e))
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def cors(self):
        origin=self.headers.get("Origin","")
        self.send_header("Access-Control-Allow-Origin",origin if origin in ALLOWED else "https://manansingh17082005-bot.github.io")
        self.send_header("Vary","Origin"); self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type"); self.send_header("Access-Control-Allow-Private-Network","true"); self.send_header("Cache-Control","no-store")
    def reply(self,code,data,ctype="application/json; charset=utf-8"):
        raw=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type",ctype); self.send_header("Content-Length",str(len(raw))); self.cors(); self.end_headers(); self.wfile.write(raw)
    def do_OPTIONS(self):
        self.send_response(204); self.cors(); self.end_headers()
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/health": self.reply(200,{"ok":True,"blender_found":bool(blender_exe()),"blender":blender_exe()}); return
        bits=path.strip("/").split("/")
        if len(bits)==2 and bits[0]=="jobs":
            with LOCK: job=dict(STATE.get(bits[1],{}))
            self.reply(200,job) if job else self.reply(404,{"error":"Job not found"})
            return
        if len(bits)==3 and bits[0]=="jobs" and bits[2]=="video":
            file=JOBS/bits[1]/"cine_ai_film.mp4"
            self.reply(200,file.read_bytes(),"video/mp4") if file.is_file() else self.reply(404,{"error":"Video not ready"})
            return
        self.reply(404,{"error":"Not found"})
    def do_POST(self):
        if urlparse(self.path).path!="/render": self.reply(404,{"error":"Not found"}); return
        origin=self.headers.get("Origin","")
        if origin and origin not in ALLOWED: self.reply(403,{"error":"Website origin not allowed"}); return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n<2 or n>1000000: raise ValueError("Storyboard must be smaller than 1 MB.")
            data=json.loads(self.rfile.read(n).decode("utf-8")); scenes=data.get("scenes")
            if not isinstance(scenes,list) or not 1<=len(scenes)<=20: raise ValueError("Storyboard must contain 1–20 scenes.")
            for s in scenes:
                if not isinstance(s,dict): raise ValueError("Invalid scene.")
                for k in ("title","action","visual_prompt"): s[k]=str(s.get(k,""))[:2500]
                s["duration_seconds"]=max(2,min(20,int(float(s.get("duration_seconds",5)))))
            data["aspect_ratio"]=data.get("aspect_ratio") if data.get("aspect_ratio") in ("16:9","9:16","1:1") else "16:9"
            job=uuid.uuid4().hex[:12]; update(job,status="queued",progress=0,message="Queued.")
            threading.Thread(target=worker,args=(job,data),daemon=True).start()
            self.reply(202,{"job_id":job,"status":"queued"})
        except Exception as e: self.reply(400,{"error":str(e)})
if __name__=="__main__":
    print("CINE AI Blender Bridge: http://127.0.0.1:%s"%PORT)
    print("Localhost only. Keep this terminal open during rendering.")
    ThreadingHTTPServer(("127.0.0.1",PORT),Handler).serve_forever()
