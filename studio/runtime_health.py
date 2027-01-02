"""Small truthful production watchdog and historical throughput estimate."""
from __future__ import annotations
import math, shutil, statistics, threading, time
from datetime import datetime,timezone

TASKS={
    "due":"Due workflow",
    "goal":"Daily goal and reward",
    "world_dispatch":"World Story rendering",
    "legacy_production":"Clay production",
    "publishing":"Publishing safety queue",
    "phone_push":"Phone notification delivery",
}

class RuntimeChecks:
    def __init__(self,clock=time.time):
        self.clock=clock;self.lock=threading.RLock();self.rows={}

    def call(self,name,fn):
        if name not in TASKS:raise ValueError("unknown scheduler task")
        started=self.clock()
        with self.lock:
            prior=self.rows.get(name,{})
            self.rows[name]={**prior,"state":"running","started_at":started}
        try:
            result=fn()
            with self.lock:
                self.rows[name]={"state":"ok","started_at":started,"finished_at":self.clock(),"failures":0,"error":None,
                                 "note":result if isinstance(result,str) else None}
            return True
        except Exception as e:
            # Never expose exception messages containing provider URLs, private keys or filenames.
            with self.lock:
                self.rows[name]={"state":"error","started_at":started,"finished_at":self.clock(),
                                 "failures":int(prior.get("failures",0))+1,"error":type(e).__name__,"note":None}
            return False

    def snapshot(self):
        now=self.clock()
        with self.lock:
            return [{"id":k,"label":label,**self.rows.get(k,{"state":"not_run"}),"age":max(0,round(now-self.rows[k]["finished_at"])) if k in self.rows and "finished_at" in self.rows[k] else None}
                    for k,label in TASKS.items()]

def throughput(episodes,render_root):
    """Only actual full render receipts with files still present. No fake productivity."""
    samples=[]
    for ep in reversed(episodes):
        r=ep.get("render") or {};m=r.get("metadata") or {};v=m.get("renderer") or {}
        if m.get("quality")!="full" or v.get("name")!="world-story":continue
        n=v.get("render_elapsed_seconds")
        if type(n) not in (int,float) or not math.isfinite(n) or n<=0:continue
        try:
            p=(render_root/r["path"]).resolve()
            if not p.is_relative_to(render_root) or not p.is_file() or p.stat().st_size!=r["bytes"]:continue
        except (OSError,TypeError,ValueError,KeyError):continue
        samples.append(float(n))
        if len(samples)>=20:break
    return {"samples":len(samples),"median_seconds":round(statistics.median(samples)) if len(samples)>=3 else None,
            "scope":"Actual full World Story render elapsed time, including any pauses; estimate available after at least three films."}

def storage(folder):
    try:
        d=shutil.disk_usage(folder)
        return {"free_bytes":d.free,"total_bytes":d.total,"low":d.free<512*1024*1024}
    except OSError:return {"free_bytes":None,"total_bytes":None,"low":None}
