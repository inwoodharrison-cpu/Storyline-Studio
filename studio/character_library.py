"""Version-pinned original character assets; owner approval and integrity gates."""
from pathlib import Path
import hashlib,json,re,os,shutil,subprocess,tempfile,sys,threading,struct
from studio.engine import WorkflowError,utc_now
ROOT=Path(__file__).resolve().parents[1]/"assets"/"character-library"
AGENT="character_designer"
ID=re.compile(r"[a-z][a-z0-9-]{1,63}")

def init(store):
    with store.connect(True) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS character_approvals(
        id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, approved_at TEXT NOT NULL, master INTEGER NOT NULL DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS episode_cast(
        episode_id INTEGER PRIMARY KEY REFERENCES episodes(id), character_id TEXT NOT NULL,
        fingerprint TEXT NOT NULL, assigned_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS character_builds(id TEXT PRIMARY KEY,status TEXT NOT NULL,updated_at TEXT NOT NULL,error TEXT)""")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_cast_master ON character_approvals(master) WHERE master=1")

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def record(identifier,root=ROOT):
    if not isinstance(identifier,str) or not ID.fullmatch(identifier): raise WorkflowError("Invalid character identifier.")
    folder=(root/identifier).resolve()
    if not folder.is_relative_to(root.resolve()):raise WorkflowError("Invalid character asset path.")
    paths={k:folder/name for k,name in {"model":"character.blend","preview":"reference.png","glb":"character.glb","metadata":"metadata.json"}.items()}
    try:
        style=json.loads((root/"style.json").read_text()); meta=json.loads(paths["metadata"].read_text())
        if not all(p.is_file() and p.stat().st_size>100 and p.resolve().is_relative_to(folder) for p in paths.values()):raise ValueError()
        with paths["model"].open("rb") as f:
            if f.read(7)!=b"BLENDER":raise ValueError()
        with paths["preview"].open("rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n":raise ValueError()
        with paths["glb"].open("rb") as f:
            magic,version,size=struct.unpack("<4sII",f.read(12))
            length,kind=struct.unpack("<I4s",f.read(8))
            if magic!=b"glTF" or version!=2 or size!=paths["glb"].stat().st_size or kind!=b"JSON" or not 1<=length<=2_000_000:raise ValueError()
            gltf=json.loads(f.read(length))
            rig_names={n.get("name") for skin in gltf.get("skins",[]) for idx in skin.get("joints",[]) if isinstance(idx,int) and 0<=idx<len(gltf.get("nodes",[])) for n in [gltf["nodes"][idx]]}
            if not set(style.get("bones",[])).issubset(rig_names):raise ValueError()
        if meta.get("style_id")!=style.get("id") or meta.get("collection")!=style.get("collection") or meta.get("rig")!=style.get("rig") or set(meta.get("bones",[]))!=set(style.get("bones",[])):raise ValueError()
        if not set(style.get("minimum_views",[])).issubset(meta.get("views",[])) or meta.get("weighted_meshes",0)!=meta.get("mesh_count",-1) or meta.get("weighted_meshes",0)<=0:raise ValueError()
        hashes={k:digest(p) for k,p in paths.items()}
        for view in style["minimum_views"]:
            file=folder/(view+".png")
            if not file.is_file() or not file.resolve().is_relative_to(folder):raise ValueError()
            hashes[view]=digest(file)
        for filename,expected in meta.get("asset_hashes",{}).items():
            if filename not in ("character.blend","character.glb","reference.png","front.png","side.png","back.png","portrait.png") or digest(folder/filename)!=expected:raise ValueError()
        hashes["style"]=digest(root/"style.json")
    except (ValueError,OSError,TypeError,struct.error,KeyError,AttributeError):raise WorkflowError("Character asset package incomplete or invalid.") from None
    fingerprint=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    return {"id":identifier,"name":meta.get("name",identifier),"metadata":meta,"style":style,"fingerprint":fingerprint,"hashes":hashes}

def list_characters(store):
    init(store)
    with store.connect() as c:
        approved={r["id"]:dict(r) for r in c.execute("SELECT * FROM character_approvals")}
        cast=[dict(x) for x in c.execute("SELECT * FROM episode_cast")]
        builds=[dict(x) for x in c.execute("SELECT * FROM character_builds ORDER BY updated_at DESC LIMIT 30")]
    rows=[]
    for folder in sorted(ROOT.glob("*-v*")):
        if not folder.is_dir():continue
        try:r=record(folder.name)
        except WorkflowError:continue
        receipt=approved.get(r["id"]); valid=bool(receipt and receipt["fingerprint"]==r["fingerprint"])
        rows.append({"id":r["id"],"name":r["name"],"profile":r["metadata"],"fingerprint":r["fingerprint"],"status":"approved" if valid else "changed" if receipt else "draft","master":bool(valid and receipt["master"]),"episodes":[x["episode_id"] for x in cast if x["character_id"]==r["id"] and x["fingerprint"]==r["fingerprint"]],"reference":f"/api/characters/{r['id']}/reference"})
    style=json.loads((ROOT/"style.json").read_text()) if (ROOT/"style.json").is_file() else {}
    return {"characters":rows,"style":style,"cast":cast,"builds":builds}

def approve(store,identifier,payload):
    if payload.get("confirm") is not True:raise WorkflowError("Explicit owner approval required.")
    init(store)
    with store.track_external_job(AGENT,"validate_character"):
        r=record(identifier)
        if payload.get("fingerprint")!=r["fingerprint"]:raise WorkflowError("Character changed; inspect the current reference sheet.")
        with store.connect(True) as c:
            master=c.execute("SELECT * FROM character_approvals WHERE master=1").fetchone()
            if master and record(master["id"])["fingerprint"]!=master["fingerprint"]:raise WorkflowError("Master asset changed; restore the approved version.")
            if not master and (payload.get("master") is not True or identifier!=r["style"].get("master_character_id")):raise WorkflowError("Approve the nominated first character as style master.")
            if master and master["id"]!=identifier and payload.get("master"):raise WorkflowError("An approved style master already exists.")
            existing=c.execute("SELECT * FROM character_approvals WHERE id=?",(identifier,)).fetchone()
            if existing:
                if existing["fingerprint"]!=r["fingerprint"]:raise WorkflowError("Approved version is immutable; create a new version.")
                return {"id":identifier,"status":"approved","master":bool(existing["master"])}
            c.execute("INSERT INTO character_approvals VALUES(?,?,?,?)",(identifier,r["fingerprint"],utc_now(),int(not master)))
            store._event(c,AGENT,"validate_character","complete","Owner approved original character asset and reference sheet.",details={"character_id":identifier,"fingerprint":r["fingerprint"]})
    return {"id":identifier,"status":"approved","master":not bool(master)}

def assign(store,episode_id,identifier):
    init(store)
    with store.track_external_job(AGENT,"cast_character",episode_id):
        r=record(identifier)
        with store.connect(True) as c:
            e=store._episode(c,episode_id)
            if e["render"] or e["approval"] or c.execute("SELECT 1 FROM render_job_attempts WHERE episode_id=? AND status='running'",(episode_id,)).fetchone():raise WorkflowError("Cast is locked once rendering starts; use a revised episode.")
            approved=c.execute("SELECT fingerprint FROM character_approvals WHERE id=?",(identifier,)).fetchone()
            if not approved or approved[0]!=r["fingerprint"]:raise WorkflowError("Only an unchanged approved character can be cast.")
            old=c.execute("SELECT * FROM episode_cast WHERE episode_id=?",(episode_id,)).fetchone()
            if old and old["fingerprint"]==r["fingerprint"]:return dict(old)
            c.execute("INSERT INTO episode_cast VALUES(?,?,?,?) ON CONFLICT(episode_id) DO UPDATE SET character_id=excluded.character_id,fingerprint=excluded.fingerprint,assigned_at=excluded.assigned_at",(episode_id,identifier,r["fingerprint"],utc_now()))
            store._event(c,AGENT,"cast_character","complete","Pinned approved character version to episode.",episode_id,{"character_id":identifier},xp=5)
            return dict(c.execute("SELECT * FROM episode_cast WHERE episode_id=?",(episode_id,)).fetchone())

def cast_for(store,episode_id):
    init(store)
    with store.connect() as c:r=c.execute("SELECT * FROM episode_cast WHERE episode_id=?",(episode_id,)).fetchone()
    if not r:return None
    row=dict(r); record_now=record(row["character_id"])
    if row["fingerprint"]!=record_now["fingerprint"]:raise WorkflowError("Pinned character asset changed; restore original bytes.")
    return row

def recommend(store,episode_id):
    """Reuse an approved exact version using a simple, auditable role-text match."""
    e=store.get_episode(episode_id)
    rows=[r for r in list_characters(store)["characters"] if r["status"]=="approved"]
    if not rows:raise WorkflowError("No approved cast available. Approve a master character first.")
    words=lambda s:set(re.findall(r"[a-z]{4,}",s.lower()))
    intent=words(e["title"]+" "+e["premise"])
    def score(row):
        p=row["profile"]
        return (len(intent & words(" ".join(str(p.get(k,"")) for k in ("name","personality","backstory","occupation")))),row["master"])
    return max(rows,key=score)

BUILD_LOCK=threading.Lock()
def create_character(store,payload):
    """One real, bounded Blender build, committing output only after validation."""
    name=payload.get("name")
    variant=payload.get("variant")
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z -]{1,30}",name) or variant not in ("courier","technician"):raise WorkflowError("Choose an original name and a supported silhouette.")
    personality=payload.get("personality","")
    if not isinstance(personality,str) or not 4<=len(personality)<=110:raise WorkflowError("Describe the original character personality (4–110 characters).")
    slug=re.sub(r"[^a-z0-9]+","-",name.lower()).strip("-");identifier=slug+"-v1"
    if not shutil.which("blender"):raise WorkflowError("Local Blender unavailable.")
    init(store)
    if not BUILD_LOCK.acquire(False):raise WorkflowError("Character Designer is already building an asset.")
    try:
        if (ROOT/identifier).exists():raise WorkflowError("Character version exists; choose a different original name.")
        with store.connect(True) as c:
            c.execute("INSERT INTO character_builds VALUES(?,?,?,NULL) ON CONFLICT(id) DO UPDATE SET status=excluded.status,updated_at=excluded.updated_at,error=NULL",(identifier,"running",utc_now()))
        with store.track_external_job(AGENT,"build_character"):
            with tempfile.TemporaryDirectory(prefix=".character-build-",dir=ROOT.parent) as temp:
                work=Path(temp);shutil.copy2(ROOT/"style.json",work/"style.json")
                profile={"id":slug,"name":name,"variant":variant,"personality":personality}
                # Art direction is fixed; only approved palette variation supported.
                for k in ("top","pants","hair","skin","trim","shoe"):
                    if k in payload:
                        if not isinstance(payload[k],str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",payload[k]):raise WorkflowError("Invalid palette colour.")
                        profile[k]=payload[k]
                (work/"profile.json").write_text(json.dumps(profile))
                tools=ROOT.parents[1]/"tools"
                subprocess.run([shutil.which("blender"),"-b","--disable-autoexec","-t","4","--python-exit-code","1","-P",str(tools/"build_character_library.py"),"--",str(work),str(work/"profile.json")],check=True,timeout=300,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                subprocess.run([sys.executable,str(tools/"build_character_reference_sheet.py"),str(work)],check=True,timeout=30,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                r=record(identifier,work)
                # Atomic rename on the same filesystem. Existing approved versions never touched.
                os.rename(work/identifier,ROOT/identifier)
                with store.connect(True) as c:
                    c.execute("UPDATE character_builds SET status='complete',updated_at=? WHERE id=?",(utc_now(),identifier))
                    store._event(c,AGENT,"build_character","complete","Original rig and four-view sheet generated; approval required.",details={"character_id":identifier,"fingerprint":r["fingerprint"]})
                return {"id":identifier,"status":"draft"}
    except (OSError,subprocess.SubprocessError,WorkflowError) as exc:
        with store.connect(True) as c:
            c.execute("UPDATE character_builds SET status='failed',updated_at=?,error=? WHERE id=? AND status='running'",(utc_now(),type(exc).__name__,identifier))
            store._event(c,AGENT,"build_character","error","Character build blocked or failed: "+type(exc).__name__)
        if isinstance(exc,WorkflowError):raise
        raise WorkflowError("Local character build failed; check Blender and reference-sheet tools.") from None
    finally:BUILD_LOCK.release()
