"""Owner-private progress backup, no provider credentials or video duplication.

HTTP authorization is the caller's responsibility. Never call for a public
request. Only a local SQLite snapshot is modified; live data is read-only.
"""
from __future__ import annotations

from contextlib import closing
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import sqlite3
import stat
import tempfile
import time
import zipfile

VERSION=1
TABLES=frozenset("""sources episodes events metric_posts metrics milestones render_job_attempts
studio_growth_manual studio_autopilot studio_daily_runs world_writer_jobs world_worker
world_writer_attempts world_batch_days world_briefs post_captions
social_jobs kit_items posted edit_notes post_plan agent_orders character_approvals
episode_cast character_builds walk_xp walk_save""".split())
MAX_RECORDS=5000
MAX_HASH_BYTES=20*1024**3
MAX_HASH_SECONDS=120
MAX_DB_BYTES=1024**3
BUF=1024*1024
SHA=re.compile(r"[0-9a-f]{64}")
SENSITIVE=re.compile(r"secret|password|credential|api.?key|token|authorization|cookie",re.I)
VIDEO_EXT={".mp4",".mov",".webm"}


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _hash(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(BUF), b""):h.update(chunk)
    return h.hexdigest()


def _schema(c):
    records=c.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND type IN ('table','view','trigger')").fetchall()
    if any(typ!="table" or name not in TABLES for typ,name in records):
        raise ValueError("Backup stopped: unknown database schema; review backup coverage before exporting.")
    tables={name for typ,name in records}
    if "episodes" not in tables:
        raise ValueError("Backup stopped: no Storyline episode table.")
    for table in tables:
        for row in c.execute(f'PRAGMA table_info("{table}")'):
            col=row[1]
            if SENSITIVE.search(col) and not (table in ("world_writer_jobs","world_writer_attempts") and col=="token"):
                raise ValueError("Backup stopped: an unexpected sensitive column needs review.")
    return tables


def _catalog(c):
    tables=_schema(c)
    counts={table:c.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] for table in sorted(tables)}
    total=c.execute("SELECT COUNT(*) FROM episodes WHERE render IS NOT NULL").fetchone()[0]
    # Extract only the three known receipt fields while the DB read view is
    # open. Never load large user metadata merely to verify media.
    rows=c.execute("""SELECT id,CASE WHEN json_valid(render) THEN json_object(
        'path',CASE WHEN length(json_extract(render,'$.path'))<=512 THEN json_extract(render,'$.path') END,
        'bytes',CASE WHEN json_type(render,'$.bytes')='integer' THEN json_extract(render,'$.bytes') END,
        'sha256',CASE WHEN length(json_extract(render,'$.sha256'))<=64 THEN json_extract(render,'$.sha256') END)
        END FROM episodes WHERE render IS NOT NULL ORDER BY id LIMIT ?""",(MAX_RECORDS,)).fetchall()
    return counts,total,rows


def _relative(raw):
    """A portable relative video name, never an absolute path/URI/traversal."""
    if not isinstance(raw,str) or len(raw)>512 or not raw or PureWindowsPath(raw).drive or PureWindowsPath(raw).root:
        return None
    if any(ord(ch)<32 or ch in '<>:"|?*' for ch in raw):return None
    name=raw.replace("\\","/")
    parts=name.split("/")
    if any(p in ("",".","..") or p.endswith((" ",".")) or PureWindowsPath(p).is_reserved() for p in parts):return None
    rel=PurePosixPath(name)
    if rel.is_absolute() or rel.suffix.lower() not in VIDEO_EXT:return None
    return rel.as_posix()


def _video_receipt(root,rel,expected_bytes,expected_hash,budget):
    row={"relative_path":rel,"expected_bytes":expected_bytes,"expected_sha256":expected_hash}
    try:
        p=root
        for part in PurePosixPath(rel).parts:
            p=p/part
            if p.is_symlink():return {**row,"state":"unsafe"}
        if not p.resolve().is_relative_to(root):return {**row,"state":"unsafe"}
        before=p.stat()
        if not stat.S_ISREG(before.st_mode):return {**row,"state":"unsafe"}
        row["actual_bytes"]=before.st_size
        if before.st_size>budget["bytes"] or time.monotonic()>budget["deadline"]:
            return {**row,"state":"not_checked"}
        flags=os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_BINARY",0)
        fd=os.open(p,flags)
        with os.fdopen(fd,"rb") as f:
            opened=os.fstat(f.fileno())
            if (opened.st_dev,opened.st_ino,opened.st_size,opened.st_mtime_ns)!=(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns):
                return {**row,"state":"changed_during_check"}
            h=hashlib.sha256()
            read=0
            for chunk in iter(lambda:f.read(BUF),b""):
                read+=len(chunk);budget["bytes"]-=len(chunk)
                if budget["bytes"]<0 or time.monotonic()>budget["deadline"]:
                    return {**row,"state":"not_checked"}
                h.update(chunk)
            after=os.fstat(f.fileno())
        final=p.stat()
        signature=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
        if read!=before.st_size or signature(before)!=signature(after) or signature(before)!=signature(final):
            return {**row,"state":"changed_during_check"}
        actual=h.hexdigest()
        return {**row,"actual_sha256":actual,"state":"verified" if read==expected_bytes and actual==expected_hash else "changed"}
    except FileNotFoundError:return {**row,"state":"missing"}
    except OSError:return {**row,"state":"unreadable"}


def _manifest(catalog,store):
    counts,total,rows=catalog
    root=Path(store.render_root).resolve()
    budget={"bytes":MAX_HASH_BYTES,"deadline":time.monotonic()+MAX_HASH_SECONDS}
    videos=[];cache={};expected=0;present={}
    for ident,raw in rows:
        try:
            r=json.loads(raw)
            rel=_relative(r.get("path"))
            b=r.get("bytes");sha=r.get("sha256")
            if not rel or type(b) is not int or not 0<b<=2**40 or not isinstance(sha,str) or not SHA.fullmatch(sha):
                raise ValueError
            expected+=b
        except (ValueError,TypeError,AttributeError):
            videos.append({"episode_id":ident,"state":"invalid_record"});continue
        key=(rel,b,sha)
        if key not in cache:cache[key]=_video_receipt(root,rel,b,sha,budget)
        row=cache[key]
        if type(row.get("actual_bytes")) is int:present[rel]=row["actual_bytes"]
        videos.append({"episode_id":ident,**row})
    states={}
    for row in videos:states[row["state"]]=states.get(row["state"],0)+1
    return {
        "version":VERSION,"created_at_utc":_now(),"scope":"owner_private_progress",
        "video_bytes_included":False,"database_rows":counts,
        "video_records":total,"listed_records":len(videos),"unlisted_records":max(0,total-len(videos)),
        "video_status_counts":states,"recorded_video_bytes_listed":expected,
        "observed_distinct_video_bytes":sum(present.values()),"videos":videos,
        "limits":{"max_records":MAX_RECORDS,"max_video_hash_bytes":MAX_HASH_BYTES,"max_video_hash_seconds":MAX_HASH_SECONDS},
        "note":"Hashes describe the files observed during export, not files copied into this archive. A missing, changed, unsafe or unchecked file is not recoverable from this archive.",
    }


def backup_manifest(store):
    """Consistent SQLite read view; actual file checks are bounded and truthful."""
    with store.connect() as c:
        c.execute("BEGIN")
        try:catalog=_catalog(c)
        finally:c.rollback()
    return _manifest(catalog,store)


def _snapshot(store,destination):
    started=time.monotonic()
    with store.connect() as src:
        page=src.execute("PRAGMA page_size").fetchone()[0]
        estimate=page*src.execute("PRAGMA page_count").fetchone()[0]
        if estimate>MAX_DB_BYTES:raise ValueError("Backup database exceeds size limit.")
        if shutil.disk_usage(destination.parent).free<estimate*3+16*1024**2:
            raise ValueError("Not enough free disk space for a safe backup snapshot.")
        def progress(status,remaining,total):
            if total*page>MAX_DB_BYTES:raise ValueError("Backup database exceeds size limit.")
            if time.monotonic()-started>120:raise TimeoutError("SQLite backup timed out.")
        with closing(sqlite3.connect(destination)) as dst:
            src.backup(dst,pages=128,progress=progress,sleep=.05)
            dst.commit()
    if destination.stat().st_size>MAX_DB_BYTES:raise ValueError("Backup database exceeds size limit.")


def _neutralize(c):
    """Preserve progress; revoke copied ephemeral authorities on the backup only."""
    tables=_schema(c);changes={}
    c.execute("PRAGMA secure_delete=ON")
    token_tables=[t for t in ("world_writer_jobs","world_writer_attempts") if t in tables]
    if token_tables:
        # Keep historical attempts joined to their writer request without
        # retaining a reusable live lease. The mapping is private and never
        # persisted in the deliverable.
        c.execute("PRAGMA temp_store=MEMORY")
        c.execute("CREATE TEMP TABLE backup_token_map(old TEXT PRIMARY KEY,new TEXT NOT NULL UNIQUE)")
        for table in token_tables:
            c.execute(f'INSERT OR IGNORE INTO backup_token_map SELECT DISTINCT token,lower(hex(randomblob(16))) FROM "{table}"')
        for table in token_tables:
            key="writer_tokens_replaced" if table=="world_writer_jobs" else "writer_attempt_tokens_replaced"
            changes[key]=c.execute(f'UPDATE "{table}" SET token=(SELECT new FROM backup_token_map WHERE old="{table}".token)').rowcount
        c.execute("DROP TABLE backup_token_map")
    if "world_writer_jobs" in tables:
        if "lease_id" in {r[1] for r in c.execute("PRAGMA table_info(world_writer_jobs)")}:
            c.execute("UPDATE world_writer_jobs SET lease_id=NULL,claimed_at=NULL")
        changes["writer_jobs_paused"]=c.execute("""UPDATE world_writer_jobs SET state='failed',error='Restored copy: review and resubmit pending request' WHERE state IN ('requested','claimed')""").rowcount
    if "world_briefs" in tables:
        changes["owner_briefs_paused"]=c.execute("""UPDATE world_briefs SET state='failed',error='Restored copy: review and retry the original brief' WHERE state IN ('queued','writing')""").rowcount
    if "world_worker" in tables:
        changes["worker_heartbeats_removed"]=c.execute("DELETE FROM world_worker").rowcount
    if "social_jobs" in tables:
        changes["social_jobs_require_review"]=c.execute("""UPDATE social_jobs SET status='needs_review',error='Restored copy: reconcile provider and approve again before retrying' WHERE status IN ('queued','submitting')""").rowcount
    if "studio_autopilot" in tables:
        changes["autopilot_disabled"]=c.execute("UPDATE studio_autopilot SET enabled=0,render_preview=0 WHERE enabled!=0 OR render_preview!=0").rowcount
    if "render_job_attempts" in tables:
        changes["render_attempts_interrupted"]=c.execute("""UPDATE render_job_attempts SET status='interrupted',error='Restored copy: verify local video and start a new attempt' WHERE status='running'""").rowcount
    return changes


def _safe_style(store,style_path):
    if style_path is None:return None
    p=Path(style_path)
    if p.is_symlink() or p.resolve()!=Path(store.path).resolve().parent/"style.json":
        raise ValueError("Only Storyline's own style.json may be included.")
    if not p.exists():return None
    if p.stat().st_size>128*1024:raise ValueError("Style metadata exceeds size limit.")
    raw=json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(raw,dict):raise ValueError("Invalid style metadata.")
    style={"ask":True,"world_story_enabled":False,"effort":"off"}
    if raw.get("language") in ("clean","cheeky","sweary"):style["language"]=raw["language"]
    if type(raw.get("world_daily_target")) is int and 5<=raw["world_daily_target"]<=10:style["world_daily_target"]=raw["world_daily_target"]
    if isinstance(raw.get("opener"),str) and len(raw["opener"])<=180:style["opener"]=raw["opener"]
    options=[]
    if isinstance(raw.get("options"),list):
        for item in raw["options"][:16]:
            if not isinstance(item,dict):continue
            text=item.get("text");mark=item.get("mark")
            if isinstance(text,str) and len(text)<=180 and type(mark) in (float,int) and math.isfinite(mark) and 0<=mark<=10:
                options.append({"text":text,"mark":mark})
    style["options"]=options
    # Preserve historical approval hints for owner review, not live authority.
    approvals={}
    ids=raw.get("greenlit")
    if isinstance(ids,list):approvals["greenlit"]=[v for v in ids[:300] if type(v) is int and v>0]
    digests=raw.get("world_greenlit")
    if isinstance(digests,dict):
        approvals["world_greenlit"]={k:v for k,v in list(digests.items())[:300] if isinstance(k,str) and k.isdigit() and isinstance(v,str) and SHA.fullmatch(v)}
    style["backup_approval_hints"]=approvals
    return style


def create_backup(store,style_path=None,out_path:Path|None=None)->Path:
    """Atomically create a private ZIP; never overwrite an existing backup."""
    if out_path is None:
        out_path,style_path=style_path,None
    if out_path is None:raise ValueError("Choose a private backup ZIP destination.")
    requested=Path(out_path)
    if requested.suffix.lower()!=".zip" or requested.exists() or requested.is_symlink():
        raise ValueError("Choose a new ZIP destination; existing files are not overwritten.")
    requested.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    target=requested.parent.resolve()/requested.name
    with tempfile.TemporaryDirectory(prefix=".storyline-backup-",dir=target.parent) as tmp:
        tmp=Path(tmp);db=tmp/"storyline.sqlite3"
        snapshot_started=_now()
        _snapshot(store,db)
        snapshot_finished=_now()
        with closing(sqlite3.connect(db)) as c:
            changes=_neutralize(c)
            c.commit()
            c.execute("PRAGMA journal_mode=DELETE")
            c.execute("VACUUM")
            if c.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise ValueError("SQLite backup failed integrity verification.")
            if c.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise ValueError("SQLite backup has broken references.")
            catalog=_catalog(c)
        manifest=_manifest(catalog,store)
        style=_safe_style(store,style_path)
        manifest["snapshot_window_utc"]={"started_at":snapshot_started,"finished_at":snapshot_finished}
        manifest["backup_safety_changes"]=changes
        manifest["database"]={"name":"storyline.sqlite3","bytes":db.stat().st_size,"sha256":_hash(db),"integrity":"ok"}
        manifest["style_included"]=style is not None
        manifest["style_note"]="Preferences sampled separately; approvals are hints requiring owner review; worker and posting configuration is excluded."
        packed=tmp/"backup.zip"
        with zipfile.ZipFile(packed,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
            z.write(db,"storyline.sqlite3")
            z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,allow_nan=False,indent=2))
            if style is not None:z.writestr("style.json",json.dumps(style,ensure_ascii=False,allow_nan=False,indent=2))
        with zipfile.ZipFile(packed) as z:
            if z.testzip() is not None:raise ValueError("Backup ZIP failed CRC verification.")
            h=hashlib.sha256()
            with z.open("storyline.sqlite3") as f:
                for chunk in iter(lambda:f.read(BUF),b""):h.update(chunk)
            if h.hexdigest()!=manifest["database"]["sha256"]:raise ValueError("Backup ZIP failed database hash verification.")
        if os.name!="nt":os.chmod(packed,0o600)
        # Same filesystem: publish in one exclusive operation without overwrite.
        os.link(packed,target)
    return target
