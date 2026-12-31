"""Explicit, opt-in ElevenLabs narration with provider character timestamps.

No requests unless the operator has configured a voice and authorised use of
their own commercial-capable account. Cached identical requests do not spend
credits again. No voice cloning.
"""
from __future__ import annotations
import base64, hashlib, json, os, re, subprocess, tempfile, urllib.parse, urllib.request, math
from pathlib import Path

class VoiceError(ValueError):pass

def configured():
    return bool(os.getenv("ELEVENLABS_API_KEY") and os.getenv("ELEVENLABS_VOICE_ID") and os.getenv("STUDIO_ELEVENLABS_AUTHORIZED")=="1")

def estimate(story):
    total=sum(len(str(x.get("narration") or "")) for x in story.get("scenes",[]) if isinstance(x,dict))
    return {"characters":total,"note":"Actual credits depend on account and chosen model; no call made."}

def words_from_alignment(alignment,text):
    if not isinstance(alignment,dict):raise VoiceError("ElevenLabs returned no usable timing.")
    ch=alignment.get("characters");st=alignment.get("character_start_times_seconds");en=alignment.get("character_end_times_seconds")
    if not all(isinstance(x,list) for x in (ch,st,en)) or not len(ch)==len(st)==len(en) or not ch or any(not isinstance(x,str) or len(x)!=1 for x in ch):
        raise VoiceError("ElevenLabs timing was incomplete.")
    original="".join(ch)
    if " ".join(original.split())!=" ".join(text.split()):raise VoiceError("Voice timing text differs from the approved narration.")
    if any(type(x) not in (float,int) or not math.isfinite(x) or x<0 for x in st+en):raise VoiceError("Invalid voice timestamps.")
    if any(st[i]>en[i] or (i and st[i]<st[i-1]) for i in range(len(st))):raise VoiceError("Unordered voice timestamps.")
    result=[]
    for m in re.finditer(r"\S+",original):
        i,j=m.span();result.append({"word":m.group(),"start":float(st[i]),"end":float(en[j-1])})
    return result

def eleven_scene(text,work,index,previous="",next_text="",ffmpeg="ffmpeg"):
    if not configured():raise VoiceError("ElevenLabs is not configured and authorised. Set the account key, chosen voice ID, and explicit authorisation on the host.")
    if not isinstance(text,str) or not text.strip() or len(text)>2000:raise VoiceError("Invalid narration text.")
    voice=os.environ["ELEVENLABS_VOICE_ID"].strip();model=os.getenv("ELEVENLABS_MODEL","eleven_multilingual_v2").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}",voice) or not re.fullmatch(r"[A-Za-z0-9_-]{2,80}",model):raise VoiceError("Choose a supported ElevenLabs voice ID and model.")
    payload={"text":text,"model_id":model}
    if previous:payload["previous_text"]=previous[-1000:]
    if next_text:payload["next_text"]=next_text[:1000]
    identity=json.dumps({"version":1,"voice":voice,"payload":payload,"format":"mp3_44100_128"},sort_keys=True,ensure_ascii=False)
    cache=Path(os.getenv("STUDIO_VOICE_CACHE",str(Path(os.getenv("STUDIO_DATA",str(Path(__file__).resolve().parents[1]/"data")))/"voice-cache"))).resolve()
    cache.mkdir(parents=True,exist_ok=True)
    cachefile=cache/(hashlib.sha256(identity.encode()).hexdigest()+".json")
    cached=cachefile.is_file()
    if cached:
        raw=cachefile.read_bytes()
    else:
        endpoint="https://api.elevenlabs.io/v1/text-to-speech/"+urllib.parse.quote(voice,safe="")+"/with-timestamps?output_format=mp3_44100_128"
        req=urllib.request.Request(endpoint,data=json.dumps(payload,ensure_ascii=False).encode(),headers={"xi-api-key":os.environ["ELEVENLABS_API_KEY"],"Content-Type":"application/json","Accept":"application/json"})
        try:
            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self,*args,**kwargs):raise VoiceError("Unexpected ElevenLabs redirect.")
            opener=urllib.request.build_opener(NoRedirect())
            with opener.open(req,timeout=90) as res:
                if res.geturl().split("?")[0]!=endpoint.split("?")[0]:raise VoiceError("Unexpected ElevenLabs redirect.")
                raw=res.read(20*1024*1024+1)
        except (OSError,ValueError) as exc:raise VoiceError("ElevenLabs narration failed; check the configured account and credits. No automatic retry or fallback.") from None
    if len(raw)>20*1024*1024:raise VoiceError("ElevenLabs reply too large.")
    try:
        response=json.loads(raw)
        timing=words_from_alignment(response.get("alignment"),text)
        audio=base64.b64decode(response["audio_base64"],validate=True)
        if not audio or len(audio)>15*1024*1024:raise ValueError()
    except (KeyError,TypeError,ValueError):raise VoiceError("ElevenLabs did not return decodable audio and matching exact word timings.") from None
    work=Path(work);mp3=work/f"eleven-{index}.mp3";wav=work/f"eleven-{index}.wav";mp3.write_bytes(audio)
    r=subprocess.run([ffmpeg,"-nostdin","-v","error","-y","-i",str(mp3),"-ar","24000","-ac","1","-c:a","pcm_s16le",str(wav)],capture_output=True,timeout=45)
    if r.returncode or not wav.is_file():raise VoiceError("Unable to decode the provider narration.")
    if not cached:
        # Atomic cache. Provider responses are private local artifacts, never served publicly.
        with tempfile.NamedTemporaryFile(dir=cache,mode="wb",delete=False) as f:f.write(raw);tmp=f.name
        os.replace(tmp,cachefile)
    return wav,timing,cached
