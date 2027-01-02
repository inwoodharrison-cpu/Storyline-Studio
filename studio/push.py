"""Owner-opt-in standard Web Push. No accounts, paid services or publishing.
Private device endpoints and VAPID key stay outside the progress-backup database.
"""
from __future__ import annotations
import base64, hashlib, importlib.util, json, os, re, sqlite3, threading, time
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit
from studio.engine import WorkflowError

CONTACT="https://storyline-studio-production.up.railway.app"
MAX_DEVICES=5
TTL=3600

def available():
    return all(importlib.util.find_spec(name) for name in ("pywebpush","cryptography","requests"))

def b64(raw):return base64.urlsafe_b64encode(raw).decode().rstrip("=")

def unb64(s,size):
    if not isinstance(s,str) or not re.fullmatch(r"[A-Za-z0-9_-]+={0,2}",s) or len(s)>130:
        raise WorkflowError("Invalid push subscription key.")
    try:raw=base64.urlsafe_b64decode(s.rstrip("=")+"="*((-len(s.rstrip("=")))%4))
    except (ValueError,TypeError):raise WorkflowError("Invalid push subscription key.") from None
    if len(raw)!=size:raise WorkflowError("Invalid push subscription key length.")
    return raw

def valid_endpoint(value):
    if not isinstance(value,str) or len(value)>2048 or len(value)<30 or any(ord(ch)<33 or ord(ch)>126 for ch in value):
        raise WorkflowError("Invalid browser push endpoint.")
    try:
        u=urlsplit(value);host=u.hostname or ""
        # Only authenticated vendor push networks. Never HTTP, custom hosts, ports, credentials or fragments.
        allowed=host=="fcm.googleapis.com" or host=="updates.push.services.mozilla.com" or host.endswith(".push.apple.com") or host=="push.apple.com"
        if not allowed or u.scheme!="https" or u.port not in (None,443) or u.username or u.password or u.fragment or not u.path or not u.path.startswith("/") or "\\" in value:raise ValueError()
    except ValueError:raise WorkflowError("Unsupported browser push service.") from None
    return value

def validated(payload):
    if not isinstance(payload,dict) or not isinstance(payload.get("keys"),dict):raise WorkflowError("Invalid browser subscription.")
    endpoint=valid_endpoint(payload.get("endpoint"));keys=payload["keys"]
    from cryptography.hazmat.primitives.asymmetric import ec
    public=unb64(keys.get("p256dh"),65);auth=unb64(keys.get("auth"),16)
    try:ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),public)
    except ValueError:raise WorkflowError("Invalid browser public key.") from None
    return {"endpoint":endpoint,"keys":{"p256dh":b64(public),"auth":b64(auth)}}

def ident(endpoint):return hashlib.sha256(endpoint.encode()).hexdigest()

class PushStore:
    def __init__(self,folder,*,send=None,clock=time.time):
        self.folder=Path(folder);self.path=self.folder/"studio-push.sqlite3";self.key=self.folder/"studio-push-private.pem"
        self.lock=threading.RLock();self.clock=clock;self._send=send or self._webpush

    def _connect(self):
        self.folder.mkdir(parents=True,exist_ok=True)
        c=sqlite3.connect(self.path,timeout=5);c.row_factory=sqlite3.Row
        if os.name!="nt":os.chmod(self.path,0o600)
        c.execute("""CREATE TABLE IF NOT EXISTS devices(
                    id TEXT PRIMARY KEY,subscription TEXT NOT NULL,created REAL NOT NULL,
                    cursor INTEGER NOT NULL,next_try REAL NOT NULL DEFAULT 0,
                    failures INTEGER NOT NULL DEFAULT 0,last_state TEXT NOT NULL DEFAULT 'subscribed',
                    last_at REAL,last_test REAL NOT NULL DEFAULT 0)""")
        return c

    def public_key(self):
        if not available():raise WorkflowError("Phone notifications are not available on this server.")
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        with self.lock:
            self.folder.mkdir(parents=True,exist_ok=True)
            if not self.key.exists():
                key=ec.generate_private_key(ec.SECP256R1())
                data=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
                try:
                    fd=os.open(self.key,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                    with os.fdopen(fd,"wb") as out:out.write(data);out.flush();os.fsync(out.fileno())
                except FileExistsError:pass
            try:key=serialization.load_pem_private_key(self.key.read_bytes(),password=None)
            except (OSError,ValueError,TypeError):raise WorkflowError("Stored notification key is unavailable; contact the studio.") from None
            return b64(key.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint))

    def subscribe(self,payload,cursor):
        # Browser owner explicitly pressed enable before providing its endpoint.
        data=validated(payload);self.public_key();key=ident(data["endpoint"])
        with self.lock,closing(self._connect()) as c,c:
            old=c.execute("SELECT * FROM devices WHERE id=?",(key,)).fetchone()
            if not old and c.execute("SELECT COUNT(*) FROM devices").fetchone()[0]>=MAX_DEVICES:raise WorkflowError("Maximum five notification devices; disable an old one first.")
            c.execute("""INSERT INTO devices(id,subscription,created,cursor) VALUES(?,?,?,?)
                       ON CONFLICT(id) DO UPDATE SET subscription=excluded.subscription,
                       failures=0,next_try=0,last_state='subscribed'""",(key,json.dumps(data),self.clock(),max(0,int(cursor))))
        return self.status(data["endpoint"])

    def status(self,endpoint):
        key=ident(valid_endpoint(endpoint))
        with self.lock,closing(self._connect()) as c:
            r=c.execute("SELECT last_state,last_at,failures FROM devices WHERE id=?",(key,)).fetchone()
            return {"subscribed":bool(r),"state":r["last_state"] if r else "disabled","last_at":r["last_at"] if r else None,"failures":r["failures"] if r else 0}

    def unsubscribe(self,endpoint):
        key=ident(valid_endpoint(endpoint))
        with self.lock,closing(self._connect()) as c,c:c.execute("DELETE FROM devices WHERE id=?",(key,))
        return {"subscribed":False,"state":"disabled"}

    def has_devices(self):
        if not self.path.exists():return False
        with self.lock,closing(self._connect()) as c:
            return bool(c.execute("SELECT 1 FROM devices WHERE last_state!='blocked' LIMIT 1").fetchone())

    def _webpush(self,subscription,message):
        from pywebpush import webpush,WebPushException
        import requests
        # Prevent redirects to an arbitrary target, even on a vendor response;
        # don't read or return provider body (it can contain device credentials).
        class NoRedirect(requests.Session):
            def request(self,*args,**kwargs):
                kwargs["allow_redirects"]=False
                return super().request(*args,**kwargs)
        with NoRedirect() as session:
            session.trust_env=False
            try:
                response=webpush(subscription_info=validated(subscription),data=json.dumps(message,separators=(",",":")),
                                 vapid_private_key=str(self.key),vapid_claims={"sub":CONTACT},
                                 ttl=TTL,timeout=5,requests_session=session)
                return int(response.status_code)
            except WebPushException as e:
                return int(e.response.status_code) if e.response is not None else 0
            except (requests.RequestException,ValueError,OSError):return 0

    def _deliver(self,c,r,message,event=None):
        now=self.clock();state="retry_pending";failures=r["failures"]+1
        # Endpoint validated again every send, even when restored/old storage is encountered.
        try:status=self._send(validated(json.loads(r["subscription"])),message)
        except (ValueError,TypeError,KeyError,WorkflowError,OSError):status=0
        if status in (404,410):
            c.execute("DELETE FROM devices WHERE id=?",(r["id"],));return "expired"
        if 200<=status<300:
            c.execute("UPDATE devices SET cursor=MAX(cursor,?),failures=0,next_try=0,last_state='accepted',last_at=? WHERE id=?",
                      (event or 0,now,r["id"]));return "accepted"
        if 300<=status<500 and status not in (408,429):state="blocked"
        elif failures>=8:state="blocked"
        c.execute("UPDATE devices SET failures=?,next_try=?,last_state=?,last_at=? WHERE id=?",
                  (failures,now+min(3600,45*2**min(failures,6)),state,now,r["id"]))
        return state

    def test(self,endpoint):
        key=ident(valid_endpoint(endpoint))
        with self.lock,closing(self._connect()) as c,c:
            r=c.execute("SELECT * FROM devices WHERE id=?",(key,)).fetchone()
            if not r:raise WorkflowError("Enable notifications on this device first.")
            now=self.clock()
            if r["last_test"] and now-r["last_test"]<60:raise WorkflowError("Wait a minute before another test notification.")
            c.execute("UPDATE devices SET last_test=? WHERE id=?",(now,key))
            return {"state":self._deliver(c,r,{"title":"Storyline","body":"Your studio notification test.","tag":"storyline-test","url":"/game#world-story"})}

    def tick(self,alerts):
        if not self.has_devices():return
        # Payloads are intentionally generic on lock screens. No title, script or private records leave the studio.
        clean=sorted((a for a in alerts if isinstance(a,dict) and type(a.get("id")) is int and a["id"]>0 and a.get("kind") in ("batch","review")),key=lambda a:a["id"])
        with self.lock,closing(self._connect()) as c,c:
            for r in c.execute("SELECT * FROM devices WHERE next_try<=? AND last_state!='blocked'",(self.clock(),)).fetchall():
                a=next((x for x in clean if x["id"]>r["cursor"]),None)
                if not a:continue
                body="Daily video production goal reached." if a["kind"]=="batch" else "A finished video is ready for your review."
                self._deliver(c,r,{"title":"Storyline","body":body,"tag":f"storyline-{a['id']}","url":"/game#world-story"},a["id"])
