"""Owner-operated live pilot, with no provider publishing or external tunnel."""
from __future__ import annotations
import os
import secrets
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def main():
    os.chdir(ROOT)
    # The pilot must never expose an unauthenticated server or post externally.
    os.environ["STUDIO_HOST"] = "127.0.0.1"
    os.environ["STUDIO_PORT"] = "8765"
    os.environ["STUDIO_ENABLE_SOCIAL_POSTING"] = "0"
    password = os.environ.get("STUDIO_PASSWORD") or secrets.token_urlsafe(24)
    if len(password) < 16 or not password.isascii():
        raise SystemExit("Set STUDIO_PASSWORD to a unique ASCII password of 16+ characters.")
    os.environ["STUDIO_PASSWORD"] = password
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", 8765))
        except OSError:
            raise SystemExit("Port 8765 is occupied. Stop the previous Studio process first.")
    # Existing production data and optional configuration are retained.
    data = Path(os.environ.get("STUDIO_DATA", str(ROOT / "data")))
    if not (data / "studio.sqlite3").exists():
        import runpy
        runpy.run_path(str(ROOT / "bootstrap.py"), run_name="__main__")
    print("\nSTORYLINE LIVE PILOT — genuine local jobs, automatic publishing OFF", flush=True)
    print("Username: studio\nSession password: " + password, flush=True)
    print("Open http://127.0.0.1:8765/game. Keep this window open.", flush=True)
    def open_when_ready():
        import base64
        headers={"Authorization":"Basic "+base64.b64encode(("studio:"+password).encode()).decode()}
        for _ in range(60):
            try:
                request=urllib.request.Request("http://127.0.0.1:8765/health",headers=headers)
                with urllib.request.urlopen(request,timeout=1) as res:
                    if res.status==200:
                        webbrowser.open("http://127.0.0.1:8765/game")
                        return
            except OSError:
                time.sleep(1)
    threading.Thread(target=open_when_ready,daemon=True).start()
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8765, access_log=False, proxy_headers=True, forwarded_allow_ips="127.0.0.1")

if __name__ == "__main__":
    main()
