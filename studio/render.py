"""Local, deterministic Storyline Studio toy-world episode renderer.

No external requests, no stock footage, no music, no account or publishing code.
"""
from __future__ import annotations
import json
import hashlib
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave
from studio.render_techniques import graphics_plan

SCENE_TYPES=("intro","object","reaction","inspection","escalation","resolution")
PROPS=("vending_machine","cloud","storm_cloud","clipboard","umbrella","receipt","warning_cone","clock","parcel","bell","door","airliner","suitcase","captain_case","ticket_booth","checkout","banana","basket","price_tag","onion")
LOCATIONS=("station","aircraft_cabin","cockpit","runway","terminal","baggage_claim","kitchen","street","shop","portrait","bedroom","field","laundry")
CHARACTERS=("auto","pip","milo","captain","clerk","barry","dex","none")
ACTIONS=("idle","clap","pilot","takeoff","queue","conveyor","luggage_pilot","point","walk","react","scan","weigh","label","sulk")
ALIASES={"hook":"intro","setup":"intro","reveal":"object","object_reveal":"object","problem":"object",
         "response":"reaction","action":"inspection","demonstration":"inspection","twist":"escalation",
         "climax":"escalation","turn":"escalation","payoff":"resolution","ending":"resolution","outro":"resolution","close":"resolution"}
DEFAULT_PROPS={"intro":["parcel"],"object":["bell"],"reaction":["clock"],"inspection":["clipboard"],
               "escalation":["storm_cloud","umbrella"],"resolution":["warning_cone","receipt"]}
KEYWORDS={
    "vending_machine":("vending machine","vending","kiosk"),
    "storm_cloud":("storm cloud","thundercloud","thunder","rain cloud","storm","lightning"),
    "cloud":("cloud",),"clipboard":("clipboard","checklist","inspection board"),
    "umbrella":("umbrella","parasol"),"receipt":("receipt","paper slip","ticket"),
    "warning_cone":("cone","hazard marker"),"clock":("clock","timepiece"),
    "parcel":("parcel","package","cardboard box"),"bell":("bell","ringer"),"door":("door","doorway"),
}
RATE=24000
OUT_FPS=24

class RenderError(RuntimeError):
    pass

def _tool(name):
    path=shutil.which(name)
    if not path:raise RenderError(f"Required local program unavailable: {name}")
    return path

def _run(args, cwd=None, timeout=180):
    try:
        result=subprocess.run([str(a) for a in args],cwd=cwd,check=False,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,timeout=timeout,text=True,errors="replace",
                              creationflags=0x4000 if os.name=="nt" else 0)  # below everything else, so the PC stays usable
    except (OSError,subprocess.TimeoutExpired) as e:
        raise RenderError(f"{Path(str(args[0])).name} could not finish: {type(e).__name__}") from e
    if result.returncode:
        raise RenderError(f"{Path(str(args[0])).name} failed: "+result.stdout[-1600:])
    return result.stdout

def _clean(value,limit=1800):
    if value is None:return ""
    if not isinstance(value,str):raise ValueError("Storyboard titles, narration and visuals must be text")
    value=" ".join(value.split())
    if len(value)>limit:raise ValueError("Storyboard text exceeds supported length")
    return value

def _typed_props(raw,text,stage,allowed=PROPS):
    warnings=[]
    if raw is not None:
        if not isinstance(raw,list) or not all(isinstance(q,str) for q in raw):raise ValueError("Scene props must be a list of template names")
        found=[]
        for p in raw:
            p=p.strip().lower().replace(" ","_")
            if p not in allowed:warnings.append("Unavailable prop template: "+p[:70])
            elif p not in found:found.append(p)
    else:
        found=[]
        text=text.lower()
        for p,words in KEYWORDS.items():
            if any(re.search(r"\b"+re.escape(w)+r"\b",text) for w in words):found.append(p)
        if "storm_cloud" in found and "cloud" in found:found.remove("cloud")
    if not found:
        warnings.append("No recognised prop: using a generic stage template; visual prose is not rendered literally.")
        found=list(DEFAULT_PROPS[stage])
    if len(found)>3:warnings.append("Only the first three recognised props fit this composition.")
    return found[:3],warnings

def normalise_storyboard(storyboard,*,style_profile="legacy"):
    if style_profile not in ("legacy","low_poly"):raise ValueError("Unknown render style profile")
    if style_profile=="low_poly":from studio.poly_timing import PROPS as poly_props,validate_scene as validate_poly
    if not isinstance(storyboard,dict):raise ValueError("Storyboard must be a JSON object")
    title=_clean(storyboard.get("title"),180)
    if not title:raise ValueError("Storyboard needs a title")
    rows=storyboard.get("scenes")
    if not isinstance(rows,list) or not 1<=len(rows)<=12:raise ValueError("Provide 1–12 scenes")
    scenes=[]
    for i,row in enumerate(rows):
        if not isinstance(row,dict):raise ValueError(f"Scene {i+1}: expected a JSON object")
        seconds=row.get("seconds")
        if type(seconds) not in (float,int) or not math.isfinite(seconds) or not .5<=seconds<=30:
            raise ValueError(f"Scene {i+1}: seconds must be between 0.5 and 30")
        scene_title=_clean(row.get("title"),180) or f"Scene {i+1}"
        visual=_clean(row.get("visual"),1000)
        narration=_clean(row.get("narration"),1800)
        name=_clean(row.get("scene_type") or "reaction",70).lower().replace(" ","_")
        stage=ALIASES.get(name,name);warnings=[]
        if stage not in SCENE_TYPES:
            if style_profile=="low_poly":raise ValueError("Unknown low-poly scene type")
            warnings.append("Unknown scene_type: using reaction template.");stage="reaction"
        raw=row.get("props")
        if style_profile=="low_poly" and raw is not None:
            if not isinstance(raw,list) or len(raw)>3 or any(not isinstance(x,str) or x.strip().lower().replace(" ","_") not in poly_props for x in raw):raise ValueError("Unsupported low-poly props")
            if len(set(x.strip().lower().replace(" ","_") for x in raw))!=len(raw):raise ValueError("Duplicate low-poly props")
        props,prop_warnings=_typed_props(raw,scene_title+" "+visual+" "+narration,stage,allowed=poly_props if style_profile=="low_poly" else PROPS)
        location=row.get("location","station");action=row.get("action","idle");character=row.get("character","auto")
        if style_profile=="legacy":
            if location not in LOCATIONS or action not in ACTIONS:raise ValueError("Unsupported location or animation action")
            if character not in CHARACTERS:raise ValueError("Unsupported character")
        if row.get("props")==[] and (style_profile=="low_poly" or location!="station" and action!="idle"):props,prop_warnings=[],[]
        if style_profile=="low_poly":character=validate_poly({"location":location,"action":action,"character":character,"props":props,"scene_type":stage})
        from studio.kit import clean_dressing
        from studio.gags import keep
        scenes.append({**clean_dressing(row),**keep(row),"title":scene_title,"visual":visual,"narration":narration,"scene_type":stage,
                       "requested_scene_type":name,"seconds":float(seconds),"props":props,"location":location,"action":action,"character":character,
                       "warnings":warnings+prop_warnings})
    if sum(r["seconds"] for r in scenes)>90:raise ValueError("Maximum storyboard duration is 90 seconds")
    narration=_clean(storyboard.get("narration"),7000)
    if narration and not any(r["narration"] for r in scenes):
        # Top-level narration is a convenience; an editable per-scene script gives better control.
        words=narration.split();total=sum(r["seconds"] for r in scenes);cursor=0;elapsed=0
        for i,r in enumerate(scenes):
            elapsed+=r["seconds"]
            end=len(words) if i==len(scenes)-1 else round(len(words)*elapsed/total)
            r["narration"]=" ".join(words[cursor:end]);cursor=end
    if style_profile=="low_poly":
        from studio.places import assign
        assign(scenes)
    # Never treat a render plan as executed native effects. The low-poly renderer
    # emits an independent eleven-technique receipt per rendered shot.
    for row in scenes:row["graphics_plan"]=graphics_plan(row)
    return {"title":title,"scenes":scenes,**({"style_profile":style_profile} if style_profile=="low_poly" else {})}

def _wav_samples(path):
    with wave.open(str(path),"rb") as fh:
        if fh.getnchannels()!=1 or fh.getsampwidth()!=2 or fh.getframerate()!=RATE:
            raise RenderError("Expected normalised mono 24 kHz PCM narration")
        return fh.readframes(fh.getnframes())

def _wav_write(path,data):
    with wave.open(str(path),"wb") as fh:
        fh.setnchannels(1);fh.setsampwidth(2);fh.setframerate(RATE);fh.writeframes(data)

def _tts(ffmpeg,text,work,i):
    source=f"narration_{i:02d}.txt";dest=f"narration_{i:02d}.wav"
    (work/source).write_text(text,encoding="utf8")
    # Textfile avoids treating a user's punctuation as FFmpeg filter syntax.
    _run([ffmpeg,"-hide_banner","-loglevel","error","-nostdin","-y","-f","lavfi","-i",
          f"flite=textfile={source}:voice=kal16","-ar",RATE,"-ac",1,"-c:a","pcm_s16le",dest],cwd=work,timeout=90)
    return _wav_samples(work/dest)

def _has_flite(ffmpeg):
    try:return re.search(r"\bflite\b",_run([ffmpeg,"-hide_banner","-filters"],timeout=15)) is not None
    except RenderError:return False

def _clock(s):
    c=max(0,round(s*100))
    return f"{c//360000}:{c//6000%60:02d}:{c//100%60:02d}.{c%100:02d}"

def _caption_word(word):
    # ASS markup never comes from the storyboard.
    word=re.sub(r"[{}\\\r\n]","",word)
    return re.sub(r"[^\w'’\-]","",word,flags=re.UNICODE)[:45].upper()

def _word_frames(scene,fps):
    """[word, first frame, last frame] within one scene, for the 3D captions."""
    words=scene["narration"].split()
    if not words:return []
    exact=scene.get("word_timing")
    if exact and len(exact)==len(words):
        times=[(max(0,x["start"]),min(scene["actual_seconds"],x["end"])) for x in exact]
    else:
        duration=min(scene["speech_seconds"] or scene["actual_seconds"],scene["actual_seconds"])
        weights=[max(1,len(w)**.5)+(0.4 if w.endswith((".","?","!")) else 0) for w in words]
        cursor=0;times=[]
        for weight in weights:
            end=cursor+duration*weight/sum(weights);times.append((cursor,end));cursor=end
    out=[[w,int(a*fps),max(int(a*fps)+1,int(b*fps))] for w,(a,b) in zip(words,times)]
    for i in range(len(out)-1):out[i][2]=max(out[i][2],out[i+1][1])
    return out

def _captions(path,scenes,width,height):
    size=max(15,round(height*.045));outline=max(2,round(height*.004))
    margin=round(height*.225)
    head=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,{size},&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},0,2,16,16,{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events=[]
    def phrase(spoken):
        """spoken: [(word, start, end)] -> one line per word, in groups of three."""
        groups=[]
        for item in spoken:
            # Up to three words, fewer when they are long, so a line never runs off the screen.
            if groups and len(groups[-1])<3 and len(" ".join(w for w,_,_ in groups[-1]+[item]))<=18:groups[-1].append(item)
            else:groups.append([item])
        for group in groups:
            for k,(_,start,end) in enumerate(group):
                if k+1<len(group):end=max(end,group[k+1][1])
                if end<=start or _clock(end)==_clock(start):continue
                line=" ".join(("{\\c&H003CC7FF&\\fscx112\\fscy112}"+w+"{\\r}") if j==k else w for j,(w,_,_) in enumerate(group))
                events.append(f"Dialogue: 0,{_clock(start)},{_clock(end)},Default,,0,0,0,,{line}")
    for scene in scenes:
        parts=[(w,_caption_word(w)) for w in scene["narration"].split()]
        parts=[(w,c) for w,c in parts if c]
        exact=scene.get("word_timing")
        if exact:
            spoken=[]
            for item in exact:
                word=_caption_word(item["word"])
                start=scene["start_seconds"]+max(0,item["start"])
                end=scene["start_seconds"]+min(scene["actual_seconds"],item["end"])
                if word and end>start:spoken.append((word,start,end))
            phrase(spoken)
            continue
        if not parts:continue
        duration=scene["speech_seconds"] or scene["actual_seconds"]
        duration=min(duration,scene["actual_seconds"])
        if duration<=0:continue
        weights=[max(1,len(w)**.5)+(0.4 if w.endswith((".","?","!")) else 0) for w,c in parts]
        total=sum(weights);cursor=scene["start_seconds"];spoken=[]
        for (_,word),weight in zip(parts,weights):
            end=cursor+duration*weight/total
            spoken.append((word,cursor,end))
            cursor=end
        phrase(spoken)
    path.write_text(head+"\n".join(events)+"\n",encoding="utf8")
    return len(events)

def _probe(ffprobe,path):
    result=json.loads(_run([ffprobe,"-v","error","-show_streams","-show_format","-of","json",str(path)],timeout=30))
    streams=result.get("streams",[])
    v=next((x for x in streams if x.get("codec_type")=="video"),None)
    a=next((x for x in streams if x.get("codec_type")=="audio"),None)
    if not v or not a:raise RenderError("Rendered file lacks expected video/audio stream")
    return {"width":v["width"],"height":v["height"],"video_codec":v["codec_name"],"audio_codec":a["codec_name"],
            "pixel_format":v.get("pix_fmt"),"fps":v.get("avg_frame_rate"),
            "duration_seconds":float(result["format"]["duration"]),"bytes":int(result["format"]["size"])}

def render_episode(storyboard,out_dir,preview=True,*,resolution=None,sample_fps=None,narration_wav=None,voice_provider="local",checkpoint_root=None,style_profile="legacy"):
    """Create episode.mp4, preview.png, metadata.json, editable storyboard and ASS captions.

    Full default is 1080x1920 at 24 real samples/sec, preview 360x640 at 12 samples/sec. Actual sampled 3D frames are
    encoded at 24 fps with frame holds (preview), not fake interpolated footage.
    For full-rate motion use sample_fps=24. A trusted caller may supply an
    original narration WAV file explicitly via the named argument.
    """
    if voice_provider not in ("local","elevenlabs","kokoro","pocket"):raise ValueError("Choose local, Pocket TTS, Kokoro, or ElevenLabs narration.")
    if voice_provider!="local" and narration_wav is not None:raise ValueError("Choose an existing original WAV or a configured voice, not both.")
    data=normalise_storyboard(storyboard,style_profile=style_profile)
    if voice_provider=="elevenlabs":
        from studio.voice import configured
        if not configured():raise RenderError("ElevenLabs not configured/authorised; no provider call made.")
        if sum(len(r["narration"]) for r in data["scenes"])>2000:raise ValueError("ElevenLabs preview episode character limit exceeded.")
    if voice_provider=="kokoro":
        from studio.kokoro_voice import status
        readiness=status()
        if not readiness["configured"]:raise RenderError("Kokoro unavailable: "+readiness["reason"])
    if voice_provider=="pocket":
        from studio.pocket_voice import status
        readiness=status()
        if not readiness["configured"]:raise RenderError("Pocket TTS unavailable: "+readiness["reason"])
    out=Path(out_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    wh=resolution or ((360,640) if preview else (1080,1920))
    if not isinstance(wh,(tuple,list)) or len(wh)!=2 or any(type(x) is not int for x in wh):
        raise ValueError("resolution must be an integer (width,height)")
    w,h=wh
    if w*16!=h*9 or w<180 or h>1920 or w%2 or h%2:raise ValueError("Use an even 9:16 size from 180×320 to 1080×1920")
    fps=sample_fps if sample_fps is not None else (12 if preview else 24)
    if type(fps) is not int or fps not in (3,4,6,8,12,24):raise ValueError("sample_fps must be one of 3, 4, 6, 8, 12, 24")
    ffmpeg,ffprobe,blender=(_tool(x) for x in ("ffmpeg","ffprobe","blender"))
    script=Path(__file__).with_name("poly_scene.py" if style_profile=="low_poly" else "blender_scene.py").resolve()
    if not script.is_file():raise RenderError("Procedural scene renderer missing")
    if narration_wav is not None:
        source=Path(narration_wav).resolve()
        if not source.is_file() or source.suffix.lower()!=".wav":raise ValueError("Provide an existing original WAV file")
    else:source=None
    with tempfile.TemporaryDirectory(dir=out,prefix=".episode-work-") as temporary:
        work=Path(temporary)
        scenes=data["scenes"]
        words=any(r["narration"] for r in scenes)
        if source:
            _run([ffmpeg,"-hide_banner","-loglevel","error","-nostdin","-y","-i",str(source),"-vn",
                  "-ar",RATE,"-ac",1,"-c:a","pcm_s16le","provided.wav"],cwd=work)
            provided=_wav_samples(work/"provided.wav");speech_total=len(provided)/(2*RATE)
            if speech_total<=0 or speech_total>90:raise RenderError("Original narration WAV must contain 0–90 seconds of audio")
            mode="provided_original_wav";scale=max(1,speech_total/sum(r["seconds"] for r in scenes))
            for r in scenes:
                r["frames"]=max(1,math.ceil(r["seconds"]*scale*fps-1e-9));r["actual_seconds"]=r["frames"]/fps
            total_frames=sum(r["frames"] for r in scenes)
            full=provided+b"\0"*max(0,(round(total_frames/fps*RATE)*2-len(provided)))
            offset=0
            for r in scenes:
                r["speech_seconds"]=max(0,min(r["actual_seconds"],speech_total-offset));offset+=r["actual_seconds"]
        else:
            if words and voice_provider=="local" and not _has_flite(ffmpeg):
                raise RenderError("Local synthetic narration unavailable; provide an original WAV or remove the narration for a silent visual proof.")
            mode={"elevenlabs":"elevenlabs_configured_voice","kokoro":"kokoro_onnx_local_cpu","pocket":"pocket_tts_local_cpu","local":"local_flite_kal16_preview_voice"}[voice_provider] if words else "silent_no_narration"
            pieces=[];told=None
            if words and voice_provider=="kokoro":
                from studio import story_voice
                if story_voice.ready():
                    try:
                        spoken=[i for i,r in enumerate(scenes) if r["narration"]]
                        told=dict(zip(spoken,story_voice.speak([scenes[i]["narration"] for i in spoken],work)));mode="storyteller_qwen3_tts_local"
                    except Exception as exc:print(f"Using the Kokoro voice this time: {exc}",flush=True)
            for i,r in enumerate(scenes):
                if told and i in told:
                    wav=told[i];pcm=_wav_samples(wav);r["voice_details"]={"provider":"storyteller_qwen3_tts_local","model":"Qwen3-TTS 1.7B Base","voice":"storyteller (invented)"}
                elif r["narration"] and voice_provider=="elevenlabs":
                    from studio.voice import eleven_scene
                    wav,timing,cached=eleven_scene(r["narration"],work,i,
                        scenes[i-1]["narration"] if i else "",scenes[i+1]["narration"] if i+1<len(scenes) else "",ffmpeg)
                    pcm=_wav_samples(wav);r["word_timing"]=timing;r["narration_cache_hit"]=cached
                elif r["narration"] and voice_provider=="kokoro":
                    from studio.kokoro_voice import kokoro_scene
                    wav,voice_meta=kokoro_scene(r["narration"],work,i)
                    pcm=_wav_samples(wav)
                    r["voice_details"]={k:v for k,v in voice_meta.items() if k!="phonemes"}
                elif r["narration"] and voice_provider=="pocket":
                    from studio.pocket_voice import pocket_scene
                    wav,voice_meta=pocket_scene(r["narration"],work,i)
                    pcm=_wav_samples(wav);r["voice_details"]=voice_meta
                else:pcm=_tts(ffmpeg,r["narration"],work,i) if r["narration"] else b""
                speech=len(pcm)/(2*RATE);r["speech_seconds"]=speech
                r.pop("mouth_cues",None)
                if pcm and style_profile=="low_poly":
                    from studio.lipsync import mouth_cues
                    scene_wav=work/f"lipsync_{i:02d}.wav";_wav_write(scene_wav,pcm)
                    r["mouth_cues"]=mouth_cues(scene_wav,r["narration"],work,i)
                if r.get("word_timing"):
                    r["caption_timing"]="provider_word_timestamps"
                elif pcm and r["narration"] and voice_provider in ("pocket","kokoro") and os.getenv("STORYLINE_WORD_ALIGN","1")!="0":
                    # Only use measured WhisperX offsets for the exact original narration audio.
                    # No remote calls, rewritten script, or invented partial timings. Missing /
                    # low-confidence assets produce an explicit estimated fallback.
                    from studio.whisperx_words import align_scene
                    aligned=align_scene(r["narration"],wav)
                    r["caption_timing"]=aligned["mode"]
                    if aligned["mode"]=="whisperx_forced_alignment":
                        r["word_timing"]=aligned["words"]
                        r["caption_alignment_quality"]=aligned["quality"]
                    else:
                        r["caption_alignment_reason"]=aligned.get("reason","Local alignment unavailable")
                elif pcm and r["narration"]:
                    r["caption_timing"]="estimated"
                if r.get("word_timing") and r["word_timing"][-1]["end"]>speech+.30:raise RenderError("Speech timestamps extend beyond the rendered audio.")
                if speech>30:raise RenderError(f"Scene {i+1} narration is too long; split it into shorter scenes.")
                r["frames"]=max(1,math.ceil(max(min(r["seconds"],speech+.45) if pcm and voice_provider in ("elevenlabs","kokoro","pocket") else r["seconds"],speech+.12 if pcm else 0)*fps-1e-9))
                r["actual_seconds"]=r["frames"]/fps
                count=round(r["actual_seconds"]*RATE)*2
                pieces.append(pcm+b"\0"*max(0,count-len(pcm)))
            full=b"".join(pieces)
        duration=sum(r["actual_seconds"] for r in scenes)
        if duration>90+1/fps:raise RenderError("Narration extends the episode over 90 seconds; shorten the storyboard")
        offset=0.0
        for r in scenes:r["start_seconds"]=offset;offset+=r["actual_seconds"]
        _wav_write(work/"episode.wav",full)
        lines=scenes  # what the script calls a line; from here on a scene is one picture
        if style_profile=="low_poly" and any(r.get("staging") for r in scenes) and os.getenv("STORYLINE_3D_CAPTIONS","1")=="1":
            from studio import beats
            for r in scenes:r["words"]=_word_frames(r,fps)
            scenes=beats.expand(scenes,fps)
        if style_profile=="low_poly":
            from studio.poly_timing import derive_scene_performance
            for r in scenes:
                a=round(r["start_seconds"]*RATE)*2;b=round((r["start_seconds"]+r["actual_seconds"])*RATE)*2
                r["performance"]=derive_scene_performance(r,full[a:b],sample_rate=RATE,fps=fps)
                cues=r.pop("mouth_cues",None)
                if cues:
                    from studio.lipsync import jaw_track
                    r["performance"].update(jaw=jaw_track(cues,r["performance"]["frames"],fps),mouth_animation_mode="rhubarb_phoneme_jaw",phoneme_lip_sync=True)
        caption_count=_captions(work/"captions.ass",lines,w,h)
        type3d=style_profile=="low_poly" and os.getenv("STORYLINE_3D_CAPTIONS","1")=="1"
        if type3d:
            for r in scenes:
                if "line" not in r:r["words"]=_word_frames(r,fps)
        music=os.getenv("STORYLINE_MUSIC","1")=="1"
        if music:
            from studio.sound import mix
            from studio.things import cues
            seed=int(hashlib.sha256(" ".join(r["narration"] for r in scenes).encode()).hexdigest()[:8],16)
            _wav_write(work/"mixed.wav",mix(full,[r["start_seconds"] for r in lines],RATE,seed,sorted(x for r in scenes for x in r["sounds"]) if scenes is not lines else cues(scenes),[]))
        # Preserve the actual committed frames if a render is interrupted.
        # Quantities, scene direction, renderer source and quality options all
        # participate in the cache identity, preventing mismatched footage.
        from studio.things import effects
        for index,r in enumerate(scenes):r["shot"]=index;r["last"]=index==len(scenes)-1;r["fx"]=[] if "line" in r else effects(r["narration"])
        # One big moment at most, and only if a line asks for one; the escalation scene wins a tie.
        climax=max((i for i,r in enumerate(scenes) if r["fx"]),key=lambda i:(scenes[i]["scene_type"]=="escalation",i),default=None)
        for index,r in enumerate(scenes):r["climax"]=index==climax
        visual_recipe={"width":w,"height":h,"sample_fps":fps,"scenes":[{k:r[k] for k in ("scene_type","props","location","place","action","character","frames","shot","lead","crew","set","climax","last","staging","view","who","sign","move","fx","narration","words","screen","quote","beat","face") if k in r} for r in scenes],
                       "source_sha256":hashlib.sha256(script.read_bytes()+script.with_name("filmcraft.py").read_bytes()+script.with_name("render_techniques.py").read_bytes()).hexdigest(),
                       "filmcraft":os.getenv("STORYLINE_FILMCRAFT","0" if preview else "1"),
                       "engine":os.getenv("STORYLINE_RENDER_ENGINE","EEVEE"),"hdri":sorted(p.name for p in (Path(__file__).resolve().parents[1]/"assets"/"polyhaven").glob("*.hdr"))+sorted(p.name for p in (Path(__file__).resolve().parents[1]/"assets"/"polyhaven"/"tex").glob("*.jpg")),"cast":os.getenv("STORYLINE_CAST","crew"),"cast_source":hashlib.sha256(script.with_name("people.py").read_bytes()+script.with_name("poly_graphics.py").read_bytes()+script.with_name("action.py").read_bytes()+script.with_name("type3d.py").read_bytes()+script.with_name("worlds.py").read_bytes()+script.with_name("backdrop.py").read_bytes()+script.with_name("shots.py").read_bytes()+script.with_name("places.py").read_bytes()+script.with_name("things.py").read_bytes()+script.with_name("gags.py").read_bytes()+script.with_name("cutting.py").read_bytes()+script.with_name("devices.py").read_bytes()+script.with_name("steps.py").read_bytes()+script.with_name("life.py").read_bytes()+script.with_name("acts.py").read_bytes()).hexdigest(),"samples":os.getenv("STORYLINE_RENDER_SAMPLES","default")}
        if any(r["character"]=="dex" for r in scenes):
            native=Path(__file__).resolve().parents[1]/"assets"/"new-cast"/"Dex_character.blend"
            if not native.is_file():
                raise RenderError("The optional licensed Dex rig is not installed; install it before rendering a Dex storyboard. No toy fallback.")
            visual_recipe["native_asset_sha256"]=hashlib.sha256(native.read_bytes()).hexdigest()
            visual_recipe["native_pose_sha256"]=hashlib.sha256(script.with_name("rig_character.py").read_bytes()).hexdigest()
        if style_profile=="low_poly":
            asset_dir=Path(__file__).resolve().parents[1]/"assets"/"poly-cast";asset=asset_dir/"Merv_lowpoly.blend";adapter=asset_dir/"merv.py"
            if not asset.is_file() or not adapter.is_file():raise RenderError("Original Merv native asset unavailable; no legacy fallback")
            library_ids={r["character"] for r in scenes}-{ "merv","none"}
            if library_ids:
                from studio.character_library import record
                visual_recipe["library_cast"]={identifier:record(identifier)["fingerprint"] for identifier in sorted(library_ids)}
                visual_recipe["library_adapter_sha256"]=hashlib.sha256(script.with_name("library_actor.py").read_bytes()).hexdigest()
            graphics=os.getenv("STORYLINE_POLY_GRAPHICS","1")
            if graphics not in ("0","1"):raise ValueError("Invalid graphics flag")
            visual_recipe.update(style_profile=style_profile,graphics=graphics,cycles_denoise=os.getenv("STORYLINE_CYCLES_DENOISE","0"),poly_asset_sha256=hashlib.sha256(asset.read_bytes()).hexdigest(),poly_adapter_sha256=hashlib.sha256(adapter.read_bytes()).hexdigest(),
                poly_timing_sha256=hashlib.sha256(script.with_name("poly_timing.py").read_bytes()).hexdigest(),poly_scene_performance_sha256=[hashlib.sha256(json.dumps(r["performance"],sort_keys=True).encode()).hexdigest() for r in scenes])
            if graphics=="1":visual_recipe.update(poly_graphics_sha256=hashlib.sha256(script.with_name("poly_graphics.py").read_bytes()+script.with_name("poly_graphics_manifest.py").read_bytes()).hexdigest())
        cache_key=hashlib.sha256(json.dumps(visual_recipe,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        frames=(Path(checkpoint_root).resolve() if checkpoint_root else out/".render-checkpoints")/cache_key;frames.mkdir(parents=True,exist_ok=True)
        # Scenes that have not changed since an earlier version are reused instead of being filmed again.
        scene_store=os.getenv("STORYLINE_SCENE_STORE");scene_keys=[]
        if scene_store and style_profile=="low_poly":
            from studio import scene_store as saved
            scene_keys=saved.keys(visual_recipe)
            saved.reuse(Path(scene_store),scene_keys,[r["frames"] for r in scenes],frames)
        job={"width":w,"height":h,"frames_dir":str(frames),"scenes":scenes,"threads":min(4,max(1,os.cpu_count() or 1)),"resume":True,"filmcraft":visual_recipe["filmcraft"]}
        if style_profile=="low_poly":job.update(style_profile=style_profile,sample_fps=fps,graphics=visual_recipe.get("graphics","0"))
        (work/"render.json").write_text(json.dumps(job,ensure_ascii=False),encoding="utf8")
        # One Blender process per episode; files and data are local.
        render_timeout=int(os.getenv("STORYLINE_RENDER_TIMEOUT","7200" if not preview else "3600"))
        if not 60<=render_timeout<=172800:raise RenderError("STORYLINE_RENDER_TIMEOUT must be 60 to 172800 seconds.")
        def film(plan):
            return _run([blender,"-b","--disable-autoexec","--factory-startup","-t",str(job["threads"]),"--python",str(script),"--",str(plan)],cwd=work,timeout=render_timeout)
        crews=max(1,min(4,int(os.getenv("STORYLINE_CREWS","1")),len(scenes))) if style_profile=="low_poly" else 1
        if crews>1:
            # Several cameras at once, each with its own scenes, because one film leaves most of the graphics card waiting.
            from concurrent.futures import ThreadPoolExecutor
            shares=[[] for _ in range(crews)];load=[0]*crews
            for i in sorted(range(len(scenes)),key=lambda i:-scenes[i]["frames"]):
                k=load.index(min(load));shares[k].append(i);load[k]+=scenes[i]["frames"]+40  # building a set costs about as much as forty frames
            plans=[]
            for k,mine in enumerate(shares):
                plans.append(work/f"render-{k}.json");plans[-1].write_text(json.dumps({**job,"only":sorted(mine)},ensure_ascii=False),encoding="utf8")
            with ThreadPoolExecutor(crews) as pool:logs="\n".join(pool.map(film,plans))
            if logs.count("STORYLINE_RENDERED")==crews:logs+=f"\nSTORYLINE_RENDERED {sum(r['frames'] for r in scenes)} NEW {sum(int(x) for x in re.findall(r'STORYLINE_RENDERED \d+ NEW (\d+)',logs))}"
        else:logs=film(work/"render.json")
        expected=sum(r["frames"] for r in scenes)
        actual=len(list(frames.glob("frame_*.png")))
        if actual!=expected or f"STORYLINE_RENDERED {expected}" not in logs:
            raise RenderError(f"Blender produced {actual}/{expected} expected animation frames: {logs[-500:]}")
        video=work/"episode.mp4"
        filters=f"fps={OUT_FPS}"+("" if type3d else ",subtitles=captions.ass")
        _run([ffmpeg,"-hide_banner","-loglevel","error","-nostdin","-y","-threads","2","-framerate",fps,
              "-i",str(frames/"frame_%06d.png"),"-i","mixed.wav" if music else "episode.wav","-vf",filters,"-c:v","libx264","-preset","veryfast",
              "-crf","21" if preview else "18","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","128k","-movflags","+faststart",
              "-t",f"{duration:.6f}",str(video)],cwd=work,timeout=600)
        info=_probe(ffprobe,video)
        if (info["width"],info["height"])!=(w,h) or abs(info["duration_seconds"]-duration)>.12:
            raise RenderError(f"Unexpected encoded resolution/duration: {info}")
        cover_at=min(.45,scenes[0]["actual_seconds"]*.45)
        _run([ffmpeg,"-hide_banner","-loglevel","error","-nostdin","-y","-ss",cover_at,"-i",str(video),
              "-frames:v","1","preview.png"],cwd=work,timeout=30)
        backend=re.findall(r"STORYLINE_RENDER_BACKEND (\w+) SAMPLES (\d+)",logs)
        if not backend:
            # Do not guess an engine from a cache; verify exact prior recipe.
            if "STORYLINE_RENDERED "+str(expected)+" NEW 0" not in logs:raise RenderError("Render backend not confirmed.")
            chosen=visual_recipe["engine"].upper()
            if chosen not in ("EEVEE","CYCLES","WORKBENCH"):raise RenderError("Unknown cached renderer")
            backend=[({"EEVEE":"BLENDER_EEVEE_NEXT","CYCLES":"CYCLES","WORKBENCH":"BLENDER_WORKBENCH"}[chosen],str(int(16 if w<=540 else 14) if visual_recipe["samples"]=="default" else int(visual_recipe["samples"])))]
        if len(set(backend))!=1:raise RenderError("Mixed render backends.")
        caption_modes={r.get("caption_timing","estimated") for r in scenes if r["narration"]}
        if caption_modes=={"provider_word_timestamps"}: caption_timing="ElevenLabs provider character timestamps grouped into words"
        elif caption_modes=={"whisperx_forced_alignment"}: caption_timing="WhisperX local model-derived forced word alignment"
        elif "whisperx_forced_alignment" in caption_modes or "provider_word_timestamps" in caption_modes: caption_timing="Mixed measured and estimated word intervals; see per-scene caption_timing"
        elif not caption_modes: caption_timing="No narration captions"
        else: caption_timing="Estimated word intervals within scene narration, not forced alignment"
        # Preserve legacy native receipts; convert validated low-poly native report
        # into the same honest, UI-safe normalized receipt shape.
        graphics_receipts=[]
        if style_profile=="legacy":
            for index,row in enumerate(scenes):
                receipt=frames/f"graphics_{index:02d}.json"
                try:
                    native=json.loads(receipt.read_text(encoding="utf8"))
                    if not isinstance(native,list) or len(native)!=11:raise ValueError("invalid receipt")
                except (OSError,ValueError):
                    native=graphics_plan(row)
                graphics_receipts.append({"scene":index+1,"title":row["title"],"techniques":native,"visual_review":"required"})
        meta={"graphics_receipts":graphics_receipts,"version":"storyline-local-render-v4","title":data["title"],"preview_mode":bool(preview),"render_backend":backend[0][0],"render_samples":int(backend[0][1]),
             "sample_fps":fps,"output_fps":OUT_FPS,"rendered_3d_frames":actual,
             "original_character":"Scene-specific cast; Dex is an adapted licensed native Blender Studio Snow rig, legacy cast uses original procedural designs", "character_ids":sorted(set(r["character"] for r in scenes)),
             "narration":mode,"music":"original, generated in code" if music else False,"caption_timing":caption_timing,
             "caption_events":caption_count,"native_rig_attribution":"Snow Rig (CC) Blender Foundation | studio.blender.org" if any(r["character"]=="dex" for r in scenes) else None,"scene_visual_scope":"Typed procedural templates; not literal arbitrary text-to-video generation.",
             "scenes":lines,**info}
        if style_profile=="low_poly":
            meta.update(version="storyline-low-poly-v1-reconstructed",style_profile=style_profile,original_character=", ".join(sorted({r["character"] for r in scenes if r["character"]!="none"})),character_performance={"mode":"Rhubarb phoneme jaw where available, otherwise PCM amplitude jaw; authored poses","phoneme_lip_sync_verified":False,"rhubarb_scenes":sum(r["performance"]["phoneme_lip_sync"] for r in scenes),"creative_review_required":True})
            if visual_recipe.get("graphics")=="1":
                from studio.poly_graphics_manifest import validate_graphics_report
                reports=[];where=[];idx=0
                for r in scenes:
                    path=frames/f"graphics_{idx:06d}.json"
                    if not path.is_file():raise RenderError("Missing graphics report for rendered scene")
                    try:report=validate_graphics_report(json.loads(path.read_text(encoding="utf8")),r.get("place") or r["location"])
                    except (OSError,ValueError) as exc:raise RenderError("Invalid low-poly graphics receipt") from exc
                    where.append(report.pop("map",None) or []);reports.append(report);idx+=r["frames"]
                    status={"Applied":"applied","Not applicable":"not_applicable","Not yet implemented":"missing"}
                    normalized=[{"technique":name,"status":status[item["status"]],"reason":item["detail"],
                                 "verification":"native_scene_configuration_not_visual_approval"} for name,item in report["effects"].items()]
                    graphics_receipts.append({"scene":len(reports),"title":r["title"],"techniques":normalized,"visual_review":"required"})
                if scenes is not lines:
                    from studio import beats
                    where=beats.where(scenes,where)
                meta["where"]=where  # what is on screen, twice a second, so the owner can tap a thing and say what to change
                meta["graphics"]={"version":"poly-graphics-v1","scenes":reports,"scope":"Authored scene configuration; not pixel-level quality approval"}
            else:
                for index,row in enumerate(scenes):graphics_receipts.append({"scene":index+1,"title":row["title"],"techniques":graphics_plan(row),"visual_review":"required"})
                meta["graphics"]={"version":"poly-graphics-v1","scenes":[],"scope":"Disabled explicitly; plan only, no native effects asserted"}
        for name in ("episode.mp4","preview.png","captions.ass"):
            os.replace(work/name,out/name)
        # Save the editable normalised script without source private WAV paths.
        (out/"storyboard.json").write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf8")
        (out/"metadata.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding="utf8")
        # Full-quality productions get an advisory audio edit report whenever
        # the isolated free Librosa environment is installed. It never retimes
        # the finished episode or automatically approves a release.
        if (not preview or os.getenv("STORYLINE_AUDIO_QA","0")=="1") and os.getenv("STORYLINE_AUDIO_QA","1")!="0":
            root=Path(__file__).resolve().parents[1]
            python=root/".audio-analysis-venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
            report_tmp=work/"audio-timing.json"
            if python.is_file():
                try:
                    _run([str(python),"-m","studio.audio_timing","--render-dir",str(out),"--out",str(report_tmp)],cwd=root,timeout=100)
                    report=json.loads(report_tmp.read_text(encoding="utf8"))
                    os.replace(report_tmp,out/"audio-timing.json")
                    meta["audio_timing_report"]={"status":"available","file":"audio-timing.json","mode":"advisory; no automatic edits","rhythm_state":report.get("rhythm_state")}
                except (RenderError,OSError,ValueError) as e:
                    meta["audio_timing_report"]={"status":"unavailable","reason":type(e).__name__,"mode":"advisory"}
            else:
                meta["audio_timing_report"]={"status":"unavailable","reason":"Optional Librosa environment not installed","mode":"advisory"}
            (out/"metadata.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding="utf8")
        if not preview and os.getenv("STORYLINE_MOTION_QA","1")!="0":
            # Cinetic and Motionmaxxing measure original output, never source
            # public music or copy external media. Reanimate is a separate
            # explicit comparison of two authorized revisions.
            try:
                from studio.motion_qa import audit
                qa_dir=work/"motion-qa"
                qa=audit(out/"episode.mp4",qa_dir,authorized=True,expect_seconds=duration,expect_fps=OUT_FPS,expect_size=(w,h),silent=not any(r["narration"] for r in scenes))
                name="motion-qa-"+qa["input"]["sha256"][:12]
                dest=out/name
                if not dest.exists():shutil.copytree(qa_dir,dest)
                meta["motion_qa"]={"status":"pass" if qa["technical_checks_passed"] else "review_required","report":name+"/summary.json","creative_review_required":True,"publish_approved":False}
            except (OSError,RuntimeError,ValueError,ImportError,KeyError,subprocess.SubprocessError) as exc:
                meta["motion_qa"]={"status":"unavailable","reason":type(exc).__name__,"creative_review_required":True,"publish_approved":False}
            (out/"metadata.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding="utf8")
        if scene_keys:saved.save(Path(scene_store),scene_keys,[r["frames"] for r in scenes],frames)
        shutil.rmtree(frames) # discard only successfully encoded checkpoint frames
    return {"video":str(out/"episode.mp4"),"preview":str(out/"preview.png"),"metadata":str(out/"metadata.json"),
            "video_path":str(out/"episode.mp4"),"preview_path":str(out/"preview.png"),"metadata_path":str(out/"metadata.json"),"info":meta}

