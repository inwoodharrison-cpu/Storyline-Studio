"""The sign-in page. A remembered cookie instead of the browser's own password box,
which phones forget and which some apps' built-in browsers never show at all."""
import base64
import hashlib
import hmac
import html
import re
import time
from pathlib import Path
from urllib.parse import parse_qs

from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

COOKIE, YEAR = "storyline", 365 * 24 * 3600
TRIES, WINDOW = 12, 15 * 60  # wrong passwords allowed for one address in 15 minutes
wrong = {}
_fonts = sorted((Path(__file__).resolve().parents[1] / "web" / "game" / "assets").glob("mona-sans-latin-standard-normal-*.woff2"))
FONT = f"/game-assets/assets/{_fonts[0].name}" if _fonts else "/no-font"


def _sign(until, secret):
    return hmac.new(secret.encode(), f"storyline-session:{until}".encode(), hashlib.sha256).hexdigest()


def known(request, secret):
    """True when the cookie was signed with this password and has not run out. Changing the password signs everybody out."""
    until, _, mark = request.cookies.get(COOKIE, "").partition(".")
    return until.isdigit() and len(until) < 13 and int(until) > time.time() and hmac.compare_digest(mark.encode(), _sign(until, secret).encode())


def basic(request, secret):
    """The PC worker, and browsers that already have the password."""
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Basic "):
        return False
    try:
        user, password = base64.b64decode(auth[6:]).decode().split(":", 1)
    except (ValueError, UnicodeError):
        return False
    return hmac.compare_digest(user.encode(), b"studio") and hmac.compare_digest(password.encode(), secret.encode())


def remember(response, request, secret):
    until = str(int(time.time()) + YEAR)
    response.set_cookie(COOKIE, f"{until}.{_sign(until, secret)}", max_age=YEAR, httponly=True, samesite="lax", secure="https" in (request.url.scheme, request.headers.get("x-forwarded-proto", "")), path="/")


def _safe(path):
    """Only ever send people on to a page of this site."""
    return path if re.fullmatch(r"/(?:[A-Za-z0-9_-][A-Za-z0-9_./-]*)?", path or "") and not path.startswith("/sign-in") else "/game"


async def answer(request, secret):
    if request.method != "POST":
        return RedirectResponse("/game", 303) if known(request, secret) else page("/game")
    origin = request.headers.get("origin")
    if origin and origin != "null" and origin != str(request.base_url).rstrip("/"):
        return JSONResponse({"error": "Cross-origin writes disabled."}, status_code=403)
    length = request.headers.get("content-length", "")
    if not length.isdigit() or int(length) > 4000:
        return JSONResponse({"error": "Request too large"}, status_code=413)
    form = parse_qs((await request.body()).decode("utf8", "replace"), keep_blank_values=True)
    to, password = _safe(form.get("to", [""])[0]), form.get("password", [""])[0].strip()
    who = request.headers.get("x-real-ip") or (request.client.host if request.client else "")
    now = time.time()
    for k in [k for k, v in wrong.items() if v[-1] < now - WINDOW]:
        del wrong[k]
    recent = [t for t in wrong.get(who, []) if t > now - WINDOW]
    if len(recent) >= TRIES:
        return page(to, "Too many tries. Wait 15 minutes, then try again.", 429)
    if not hmac.compare_digest(password.encode(), secret.encode()):
        wrong[who] = [*recent, now]
        return page(to, "That password is not right. Check it and try again.")
    wrong.pop(who, None)
    response = RedirectResponse(to, 303, headers={"Cache-Control": "no-store"})
    remember(response, request, secret)
    return response


def _smack(page_html):
    """Smack Ops has its own sign-in look. Its pictures are written into the page, so nothing new is public."""
    ui = Path(__file__).resolve().parents[1] / "web" / "game" / "real" / "ui"
    try:
        back, logo = (base64.b64encode((ui / n).read_bytes()).decode() for n in ("loading.jpg", "smackops.svg"))
    except OSError:
        return page_html
    anton = next((ui.parents[1] / "assets").glob("Anton*.woff2"), None)
    one = (f"@font-face{{font-family:SOA;src:url(data:font/woff2;base64,{base64.b64encode(anton.read_bytes()).decode()}) format('woff2')}}"
           "*,input,button{font-family:SOA,system-ui,sans-serif!important;font-weight:400!important;font-synthesis:none;"
           "font-stretch:100%!important;letter-spacing:.035em}") if anton else ""
    css = one + (f"html{{background:#05070c}}body{{background:linear-gradient(rgba(4,7,14,.35),rgba(4,7,14,.75)),url(data:image/jpeg;base64,{back}) 66% center/cover fixed}}"
           "main{background:rgb(10 14 24/.92);border-radius:8px}img{width:100%;height:auto;border-radius:0}h1{font-size:22px}p{color:#c4cde0}"
           "input[name=password],.go{border-radius:4px}.go{background:#ff7a1a;color:#140700}:focus-visible{outline-color:#ffb066}"
           "@media (max-height:520px){body{padding:8px}main{padding:16px 24px}img{width:130px;margin:0 auto}h1{margin-top:4px;font-size:18px}p{margin-bottom:8px}.go{margin-top:8px}}")
    page_html = re.sub(r'<img src="/icon-192.png" alt="">', lambda m: f'<img src="data:image/svg+xml;base64,{logo}" alt="Smack Ops 2">', page_html)
    page_html = re.sub(r'<link rel="(?:icon|apple-touch-icon|manifest)"[^>]*>', "", page_html)
    return page_html.replace("</style>", css + "</style>").replace("#2a0d78\"", "#05070c\"").replace("Sign in to Storyline", "Sign in to Smack Ops 2")


def page(to="/game", problem="", status=401):
    said = f'<p class="problem" role="alert">{html.escape(problem)}</p>' if problem else ""
    body = PAGE.replace("{to}", html.escape(_safe(to))).replace("{problem}", said).replace("{font}", FONT)
    return HTMLResponse(_smack(body) if _safe(to).startswith("/smackops") else body, status_code=status,
                        headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin"})


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#2a0d78"><title>Sign in to Storyline</title><link rel="icon" href="/icon-48.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/manifest.webmanifest">
<style>
@font-face{font-family:Mona;src:url({font}) format("woff2");font-weight:200 900;font-stretch:75% 125%;font-display:swap}
*{box-sizing:border-box}html{height:100%;background:#1b0a55}
body{margin:0;min-height:100%;min-height:100dvh;display:grid;place-items:center;padding:24px;font:400 17px/1.5 Mona,system-ui,sans-serif;color:#f3f6ff;
background:radial-gradient(90% 70% at 100% 0,#1557d6,transparent 70%),radial-gradient(90% 70% at 0 100%,#a3079b,transparent 70%),#2a0d78}
main{width:min(400px,100%);padding:32px;border-radius:24px;background:linear-gradient(165deg,rgb(58 38 128/.92),rgb(20 11 56/.95) 60%);border:1px solid rgb(255 255 255/.14)}
img{display:block;width:72px;height:72px;border-radius:18px}h1{margin:20px 0 4px;font-size:28px;line-height:1.15;font-weight:750;font-stretch:120%}
p{margin:0 0 24px;color:#d2ccf3}label{display:block;margin-bottom:8px;font-weight:600}
.field{position:relative}input[name=password]{width:100%;height:52px;padding:0 76px 0 16px;border-radius:14px;border:1px solid rgb(255 255 255/.28);background:rgb(8 3 30/.6);color:#fff;font:inherit}
.show{position:absolute;right:4px;top:4px;height:44px;padding:0 14px;border:0;border-radius:11px;background:none;color:#d2ccf3;font:inherit;font-weight:600;cursor:pointer}
.go{width:100%;height:52px;margin-top:16px;border:0;border-radius:14px;background:#7cf29a;color:#06210f;font:inherit;font-weight:700;cursor:pointer}
:focus-visible{outline:3px solid #37d6ff;outline-offset:2px}.problem{margin:14px 0 0;color:#ffc1d2}.user{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
</style></head><body><main><img src="/icon-192.png" alt=""><h1>Sign in to Storyline</h1><p>This device will stay signed in.</p>
<form method="post" action="/sign-in"><input class="user" name="username" value="studio" autocomplete="username" tabindex="-1" aria-hidden="true" readonly><input type="hidden" name="to" value="{to}">
<label for="password">Password</label><div class="field"><input id="password" name="password" type="password" autocomplete="current-password" autocapitalize="none" autocorrect="off" spellcheck="false" required autofocus>
<button class="show" type="button" aria-controls="password">Show</button></div>{problem}<button class="go">Sign in</button></form></main>
<script>const b=document.querySelector(".show"),i=document.querySelector("#password");b.onclick=()=>{const s=i.type==="password";i.type=s?"text":"password";b.textContent=s?"Hide":"Show";i.focus()}</script></body></html>"""
