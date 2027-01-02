"""Smack Ops multiplayer. Rooms and a relay: the host's browser runs the match, this only passes messages on.
Also the invite link, which lets a friend into Smack Ops and nothing else."""
import asyncio
import base64
import hashlib
import hmac
import json
import os
import secrets

from fastapi import WebSocket, WebSocketDisconnect

from studio import signin

GUEST, MONTH = "smackguest", 30 * 24 * 3600
MAX_ROOMS, MAX_GUESTS, MAX_MESSAGE, MAX_SOCKETS = 20, 9, 32_000, 80
rooms = {}
sockets = set()


def token(secret):
    """Changing the password, or SMACK_INVITE_ROUND, ends every invite sent so far."""
    text = "smack-invite:" + os.getenv("SMACK_INVITE_ROUND", "1")
    return base64.urlsafe_b64encode(hmac.new(secret.encode(), text.encode(), hashlib.sha256).digest()[:18]).decode()


def invited(cookie, secret):
    return hmac.compare_digest(cookie.encode(), token(secret).encode())


def open_to_guests(path, method):
    """The only things an invite opens: the game, its files and its live socket."""
    return method in ("GET", "HEAD") and (path in ("/smackops", "/smackops.webmanifest") or (path.startswith("/game-assets/") and ".." not in path))


def clean(text, most=16):
    """Any name at all, as long as it fits the scoreboard."""
    return "".join(c for c in str(text or "") if c.isprintable())[:most].strip() or "No name"


def new_code():
    while True:
        code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))
        if code not in rooms:
            return code


async def send(ws, message):
    try:
        await asyncio.wait_for(ws.send_text(json.dumps(message, separators=(",", ":"))), 2)
    except Exception:
        pass  # Their own receive loop notices and tidies up.


def listing():
    return [{"code": c, "host": r["name"], "map": r["map"], "players": 1 + len(r["guests"])} for c, r in rooms.items()]


def allowed(ws, secret):
    origin = ws.headers.get("origin", "")
    if origin and origin.split("://", 1)[-1] != ws.headers.get("host", ""):
        return False
    return not secret or signin.known(ws, secret) or signin.basic(ws, secret) or invited(ws.cookies.get(GUEST, ""), secret)


async def serve(ws: WebSocket, secret):
    if not allowed(ws, secret) or len(sockets) >= MAX_SOCKETS:
        await ws.close(code=1008)
        return
    await ws.accept()
    sockets.add(ws)
    code, number = None, None  # number 0 is the host
    try:
        while True:
            text = await ws.receive_text()
            if len(text) > MAX_MESSAGE:
                break
            try:
                m = json.loads(text)
                kind = m.get("t")
            except (ValueError, AttributeError):
                break
            room = rooms.get(code)
            if kind == "list":
                await send(ws, {"t": "rooms", "rooms": listing()})
            elif kind in ("host", "join", "quick") and code is None:
                wanted = str(m.get("code", "")).upper()[:4]
                if kind == "quick":
                    # Everyone who searches lands in the same game. Nothing is awaited between
                    # looking and opening one, so two people pressing at once still meet.
                    wanted = next((c for c, r in rooms.items() if r["quick"] and len(r["guests"]) < MAX_GUESTS), "")
                    kind = "join" if wanted else "host"
                if kind == "host":
                    if len(rooms) >= MAX_ROOMS:
                        await send(ws, {"t": "no", "why": "Too many games are running. Join one instead."})
                        continue
                    code = new_code()
                    number = 0
                    rooms[code] = {"host": ws, "guests": {}, "next": 1, "quick": m.get("t") == "quick",
                                   "name": clean(m.get("name")), "map": clean(m.get("map"), 20)}
                    await send(ws, {"t": "hosted", "code": code})
                    continue
                target = rooms.get(wanted)
                if not target:
                    await send(ws, {"t": "no", "why": "No game with that code"})
                elif len(target["guests"]) >= MAX_GUESTS:
                    await send(ws, {"t": "no", "why": "That game is full"})
                else:
                    code, number = wanted, target["next"]
                    target["next"] += 1
                    target["guests"][number] = ws
                    await send(ws, {"t": "joined", "code": code, "host": target["name"]})
                    await send(target["host"], {"t": "peer", "id": number, "name": clean(m.get("name")), "cls": m.get("cls")})
            elif kind == "d" and room:
                if number:
                    await send(room["host"], {"t": "d", "from": number, "d": m.get("d")})
                else:
                    to = m.get("to")
                    await asyncio.gather(*(send(w, {"t": "d", "d": m.get("d")}) for n, w in list(room["guests"].items()) if to in (None, n)))
            elif kind == "leave":
                break
    except (WebSocketDisconnect, RuntimeError, KeyError):
        pass
    finally:
        sockets.discard(ws)
        room = rooms.get(code)
        if room and number == 0:
            del rooms[code]
            for other in list(room["guests"].values()):
                await send(other, {"t": "closed"})
        elif room and room["guests"].pop(number, None) is not None:
            await send(room["host"], {"t": "gone", "id": number})
        try:
            await ws.close()
        except Exception:
            pass
