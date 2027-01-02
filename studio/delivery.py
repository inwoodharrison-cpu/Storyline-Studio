"""Private metadata-only delivery packet for an exact approved full video.

No MP4 bytes travel in the archive, no provider calls or publication actions.
Authored shot plans and verified file metadata are separate; missing render
receipt times stay blank rather than being reconstructed from scene lengths.
"""
import csv
import io
import json
import math
import zipfile
from studio.engine import WorkflowError
from studio import kit, world_story
from studio.social_queue import checked_path


def _json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)


def _time_rows(episode):
    renderer=(episode.get("render") or {}).get("metadata",{}).get("renderer")
    if not isinstance(renderer,dict):return []
    raw=renderer.get("shot_timing")
    if not isinstance(raw,list):return []
    duration=((episode.get("render") or {}).get("video_probe") or {}).get("duration_seconds")
    out=[]
    for r in raw:
        if not isinstance(r,dict):continue
        idx,line,start,end=(r.get(k) for k in ("idx","line","start","end"))
        if type(idx) is not int or idx<0 or type(line) is not int or line<1:continue
        if any(type(t) not in (int,float) or not math.isfinite(t) for t in (start,end)) or not 0<=start<end:continue
        if type(duration) in (int,float) and math.isfinite(duration) and end>duration+0.1:continue
        q={"idx":idx,"line":line,"start":start,"end":end}
        if type(r.get("source")) is int and r["source"]>=0:q["source"]=r["source"]
        out.append(q)
    return out


def _packet_shots(episode):
    plan=world_story.plan_for(episode)
    receipts=_time_rows(episode)
    rows=[]
    if plan:
        # Use only authored public production fields, not arbitrary internal
        # record/metadata dictionaries.
        keys=("who","cam","place","do","face","on","thing","hold","has","set","label","sign","acts",
              "turn","pos","frame","orbit","over","fx","sfx","sfxAt")
        spoken=[];idx=0
        for line_n,line in enumerate(plan["lines"],1):
            say=line["say"];spoken.append(say);words=say.split()
            for shot in line["shots"]:
                cut=shot.get("on",0)
                exact=[r for r in receipts if r["line"]==line_n and r.get("source",r["idx"])==idx]
                matching=exact[0] if len(exact)==1 else None
                rows.append({"shot":idx+1,"line":line_n,"narration":say,
                    "cut_word":words[cut] if type(cut) is int and 0<=cut<len(words) else None,
                    "authored":{k:shot[k] for k in keys if k in shot},
                    "start":matching["start"] if matching else None,"end":matching["end"] if matching else None})
                idx+=1
        return spoken,rows,receipts,"world"
    scenes=(episode.get("storyboard") or {}).get("scenes") or []
    spoken=[]
    for i,s in enumerate(scenes,1):
        say=s.get("narration") or "";spoken.append(say)
        rows.append({"shot":i,"line":i,"narration":say,"cut_word":None,
                     "authored":{k:s[k] for k in ("title","visual","location","action","character","props","scene_type") if k in s},
                     "start":None,"end":None})
    if not spoken:
        narration=(episode.get("script") or {}).get("narration")
        if isinstance(narration,str):spoken=[narration]
    return spoken,rows,[],"clay"


def _csv_cell(v):
    if v is None:return ""
    if isinstance(v,(list,dict)):v=json.dumps(v,ensure_ascii=False)
    # Avoid spreadsheet formula injection; the exact original remains in JSON.
    if isinstance(v,str) and v.lstrip()[:1] in ("=","+","-","@"):return "'"+v
    return v


def create_packet(store,episode_id)->bytes:
    kit.init(store)
    episode=store.get_episode(episode_id)
    if not kit._delivery_ready(store,episode):raise WorkflowError("Approve an available full-quality video first.")
    path_hint=(store.render_root/episode["render"]["path"]).resolve()
    try:before=path_hint.stat()
    except OSError:raise WorkflowError("The approved video is missing.") from None
    path,sha=checked_path(store,episode)
    r=episode["render"]
    # Capture the captions and the approval/render record together after
    # hashing so a concurrently changed episode cannot leak stale captions.
    with store.connect() as c:
        c.execute("BEGIN")
        latest=store._episode(c,episode_id)
        if latest.get("render")!=r or latest.get("approval")!=episode.get("approval"):
            raise WorkflowError("The approved video changed. Refresh before exporting.")
        captions=kit._caption_rows(c,latest)
    try:after=path.stat()
    except OSError:raise WorkflowError("The approved video is missing.") from None
    if (after.st_size,after.st_mtime_ns,after.st_ino)!=(r["bytes"],before.st_mtime_ns,before.st_ino):
        raise WorkflowError("The approved video has changed.")
    spoken,shots,receipts,kind=_packet_shots(episode)
    probe=r.get("video_probe") or {}
    manifest={"episode_id":episode["id"],"title":episode["title"],"format":kind,
              "approved_at":episode["approval"].get("at"),"video":{"filename":path.name,"bytes":r["bytes"],"sha256":sha,
              "duration_seconds":probe.get("duration_seconds"),"width":probe.get("width"),"height":probe.get("height")},
              "scope":"Metadata-only private snapshot; video is not included. File hash and size checked at export. No platform posting or audience verification.",
              "timing_scope":"Only actual stored render receipt times are included; blank means no exact unambiguous receipt. Creative and receipt timing quality are not independently remeasured.",
              "manual_captions":{p:{"saved":v["saved"],"updated_at":v["updated_at"]} for p,v in captions.items()}}
    csv_buf=io.StringIO(newline="")
    writer=csv.writer(csv_buf);writer.writerow(["shot","line","cut_word","narration","camera","cast","place","action","props","start","end"])
    for q in shots:
        a=q["authored"];writer.writerow([_csv_cell(v) for v in (q["shot"],q["line"],q["cut_word"],q["narration"],a.get("cam"),a.get("who"),a.get("place"),a.get("do"),a.get("thing",a.get("props")),q["start"],q["end"])])
    files={"manifest.json":_json(manifest),"script.txt":"\n".join(spoken),"shots.json":_json({"shots":shots,"render_receipts":receipts}),
           "shots.csv":csv_buf.getvalue(), **{f"caption-{p}.txt":v["caption"] for p,v in captions.items()}}
    plan=world_story.plan_for(episode)
    if plan:
        names=("Hook and first proof","World examples","Narrator exception","Conflict and cost","Climax and clever choice","Twist and heart")
        six=[]
        for i,name in enumerate(names):
            lo=i*len(spoken)//6+1;hi=(i+1)*len(spoken)//6
            group=[q for q in shots if lo<=q["line"]<=hi]
            exact=bool(group and all(q["start"] is not None and q["end"] is not None for q in group))
            six.append({"act":i+1,"name":name,"target_window_seconds":[i*10,(i+1)*10],
                        "narration":spoken[lo-1:hi],"shots":group,
                        "actual_start":min(q["start"] for q in group) if exact else None,
                        "actual_end":max(q["end"] for q in group) if exact else None})
        files["six-act-plan.json"]=_json({"format":"Original six-act World Story","target_duration_seconds":60,
             "actual_duration_seconds":probe.get("duration_seconds"),"timing_scope":"Target windows are editorial planning only. Actual ranges come from recorded shot timings; not six artificially retimed clips.","acts":six})
        files["character-bible.json"]=_json({"cast":[{"id":k,"source_model":v["existing"],"outfit":world_story.OUTFITS[k][v.get("outfit",0)]} for k,v in plan.get("cast",{}).items() if k in world_story.OUTFITS],
             "scope":"Approved original cast and episode wardrobe; consistent throughout the plan."})
    if sum(len(t.encode("utf-8")) for t in files.values())>2*1024*1024:raise WorkflowError("Delivery metadata exceeds the safe export size.")
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,text in files.items():z.writestr(name,text)
    return out.getvalue()
