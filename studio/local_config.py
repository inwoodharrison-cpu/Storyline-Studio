"""Owner-local social credentials. Never included in project packages or API output."""
from __future__ import annotations
import json, os, tempfile
from pathlib import Path
KEYS={"STUDIO_BUFFER_API_KEY","STUDIO_BUFFER_ORGANIZATION_ID","STUDIO_YOUTUBE_CLIENT_ID","STUDIO_YOUTUBE_CLIENT_SECRET","STUDIO_YOUTUBE_REFRESH_TOKEN","STUDIO_ENABLE_SOCIAL_POSTING"}
def file_path():
    if os.name=="nt":
        root=Path(os.getenv("LOCALAPPDATA",str(Path.home()))) / "StorylineStudio"
    else:root=Path.home()/".config"/"storyline-studio"
    return root/"social-credentials.json"
def load():
    p=file_path()
    if not p.is_file():return {}
    if p.is_symlink():raise ValueError("Social credential file must not be a symlink.")
    if os.name!="nt" and p.stat().st_mode&0o077:raise ValueError("Social credential file must have owner-only permissions (chmod 600).")
    if p.stat().st_size>16000:raise ValueError("Invalid local credential file.")
    data=json.loads(p.read_text(encoding="utf8"))
    if not isinstance(data,dict):raise ValueError("Invalid local credentials.")
    return {k:v for k,v in data.items() if k in KEYS and isinstance(v,str) and 0<len(v)<=8192}
def apply():
    for k,v in load().items():os.environ.setdefault(k,v)
def save(data):
    p=file_path();p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    prior=load();prior.update({k:v for k,v in data.items() if k in KEYS and isinstance(v,str)})
    fd,tmp=tempfile.mkstemp(prefix=".credentials-",dir=p.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf8") as f:json.dump(prior,f)
        if os.name!="nt":os.chmod(tmp,0o600)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
