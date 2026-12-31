"""Official social transport, with no posts until the caller submits an approved manifest.

YouTube: Google OAuth client with YouTube Data API enabled (within quota), refresh token
issued for youtube.upload + youtube.readonly scopes. A channel OAuth grant is required.
STUDIO_YOUTUBE_CLIENT_ID, STUDIO_YOUTUBE_CLIENT_SECRET, STUDIO_YOUTUBE_REFRESH_TOKEN.
A single authenticated channel is required: if Google returns several, re-authorize
the correct brand channel. Check Google/YouTube eligibility before production use.

Instagram/TikTok: Buffer Free personal API key with assets:write, posts:write,
posts:read and channel/account read scopes (plus assets:read for asset inspection).
STUDIO_BUFFER_API_KEY, STUDIO_BUFFER_ORGANIZATION_ID. Buffer is an approved publishing
partner. The Free plan supports automatic Instagram professional and TikTok posts;
YouTube Shorts go through Google directly since Buffer Free is reminder-only for them.
No Metricool, direct private-use TikTok API, browser automation or paid API calls.

Official references:
https://developers.google.com/youtube/data/guides/using_resumable_upload_protocol
https://developers.google.com/youtube/data/reference/rest/v3/videos
https://developers.buffer.com/guides/hosting-media.html
https://developers.buffer.com/guides/posts-and-scheduling.html
https://developers.buffer.com/types/CreatePostInput.html
https://developers.buffer.com/types/Post.html

accounts() queries authorized accounts; no mutations other than OAuth token refresh.
submit(path, manifest) schedules exactly one approved, SHA-256-pinned MP4, returns a
remote receipt. check(manifest, receipt) returns updated provider state.
The caller must persist its per-destination in-flight marker BEFORE submit and MUST
NOT auto-retry an ambiguous write (including process death awaiting a receipt).
Credentials only in the server environment; never serialized, sent to returned
untrusted URLs, or echoed in exceptions. All endpoints are fixed official hosts.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping

YOUTUBE = "youtube_shorts"
INSTAGRAM = "instagram_reels"
TIKTOK = "tiktok"
PROVIDERS = {YOUTUBE:"youtube_data_api", INSTAGRAM:"buffer", TIKTOK:"buffer"}
MAX_BYTES = 100 * 1024 * 1024
_YT_API = "https://www.googleapis.com/youtube/v3"
_BUFFER_API = "https://api.buffer.com"
_BUFFER_UPLOAD = "https://uploads.buffer.com/uploads"
_YT_TOKEN = "https://oauth2.googleapis.com/token"
_YT_RESUMABLE = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet%2Cstatus"
_API_HOSTS = frozenset(("www.googleapis.com","youtube.googleapis.com","oauth2.googleapis.com","api.buffer.com","uploads.buffer.com"))
_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,200}$")
_SHA = re.compile(r"^[0-9a-f]{64}$")


class TransportError(RuntimeError):
    """A sanitized failure. ambiguous=True => a post may exist; do NOT auto-retry."""
    def __init__(self, message: str, *, ambiguous: bool = False):
        super().__init__(message)
        self.ambiguous = ambiguous


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _api_url(url: str, hosts: frozenset[str] = _API_HOSTS) -> urllib.parse.SplitResult:
    try:
        u = urllib.parse.urlsplit(url)
        good = (u.scheme == "https" and u.hostname in hosts and
                not u.username and not u.password and u.port in (None, 443) and not u.fragment)
    except (TypeError, ValueError):
        good = False
    if not good:
        raise TransportError("Unsafe or unexpected provider URL rejected.")
    return u


def _request(method: str, url: str, *, token: str | None = None,
             headers: dict[str,str] | None = None, data: bytes | None = None,
             obj: dict[str,Any] | None = None, write: bool = False,
             timeout: float = 25) -> tuple[dict[str,Any], Mapping[str,str]]:
    _api_url(url)
    hdr = {"Accept":"application/json", **(headers or {})}
    if token:
        hdr["Authorization"] = "Bearer " + token
    if obj is not None:
        hdr["Content-Type"] = "application/json"
        data = json.dumps(obj, ensure_ascii=False, separators=(",",":")).encode()
    req = urllib.request.Request(url, data=data, headers=hdr, method=method)
    try:
        with urllib.request.build_opener(_NoRedirect()).open(req, timeout=timeout) as res:
            raw = res.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise TransportError("Provider response was unexpectedly large.", ambiguous=write)
            try:
                body = json.loads(raw.decode()) if raw.strip() else {}
            except (ValueError, UnicodeError) as exc:
                raise TransportError("Provider returned invalid JSON.", ambiguous=write) from exc
            if not isinstance(body, dict):
                raise TransportError("Provider response was not an object.", ambiguous=write)
            return body, res.headers
    except urllib.error.HTTPError as exc:
        # A rejected (400/401/403/404/413/422) write is clear; a server fault,
        # timeout, redirect, conflict, throttle etc. is unknown.
        raise TransportError(f"Provider rejected request (HTTP {exc.code}).",
                             ambiguous=write and exc.code not in (400,401,403,404,413,422)) from None
    except (OSError, TimeoutError, urllib.error.URLError):
        raise TransportError("Could not reach provider; verify its status before any retry.",
                             ambiguous=write) from None


def _env(name: str) -> str:
    return os.getenv(name, "").strip()


def _safe_id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _ID_PATTERN.fullmatch(value):
        raise TransportError(f"Invalid or missing {field}.")
    return value


def _query(base: str, args: dict[str, str]) -> str:
    return base + "?" + urllib.parse.urlencode(args)


def _youtube_configured() -> bool:
    return all(_env(key) for key in ("STUDIO_YOUTUBE_CLIENT_ID","STUDIO_YOUTUBE_CLIENT_SECRET",
                                    "STUDIO_YOUTUBE_REFRESH_TOKEN"))


def _youtube_token() -> str:
    if not _youtube_configured():
        raise TransportError("Google OAuth connection not configured.")
    data = urllib.parse.urlencode({
        "client_id": _env("STUDIO_YOUTUBE_CLIENT_ID"),
        "client_secret": _env("STUDIO_YOUTUBE_CLIENT_SECRET"),
        "refresh_token": _env("STUDIO_YOUTUBE_REFRESH_TOKEN"),
        "grant_type":"refresh_token"
    }).encode()
    body,_ = _request("POST", _YT_TOKEN, data=data,
                      headers={"Content-Type":"application/x-www-form-urlencoded"})
    tok = body.get("access_token")
    if not isinstance(tok,str) or not tok:
        raise TransportError("Google OAuth refresh returned no access token.")
    scopes = body.get("scope")
    if isinstance(scopes,str):
        scope_set = set(scopes.split())
        general = {"https://www.googleapis.com/auth/youtube","https://www.googleapis.com/auth/youtube.force-ssl"}
        if not (scope_set & general or {"https://www.googleapis.com/auth/youtube.upload",
                                         "https://www.googleapis.com/auth/youtube.readonly"} <= scope_set):
            raise TransportError("Google OAuth needs both YouTube upload and read authorization.")
    return tok


def _youtube_channel(token: str) -> dict[str, Any]:
    body,_ = _request("GET", _query(_YT_API+"/channels", {"mine":"true","part":"snippet","maxResults":"50"}), token=token)
    channels = body.get("items")
    if not isinstance(channels,list) or len(channels) != 1 or body.get("nextPageToken"):
        raise TransportError("Connect exactly one YouTube channel to avoid an ambiguous upload destination.")
    item = channels[0]
    if not isinstance(item,dict):
        raise TransportError("Invalid YouTube account response.")
    ch = _safe_id(item.get("id"), "YouTube channel ID")
    snippet = item.get("snippet")
    title = snippet.get("title") if isinstance(snippet,dict) else None
    return {"platform":YOUTUBE, "account_id":ch, "label":str(title or ch),
            "provider":PROVIDERS[YOUTUBE], "ready":True}


def _buffer_configured() -> bool:
    return bool(_env("STUDIO_BUFFER_API_KEY") and _env("STUDIO_BUFFER_ORGANIZATION_ID"))


def _buffer_config() -> tuple[str,str]:
    if not _buffer_configured():
        raise TransportError("Buffer API key and organization are not configured.")
    return _env("STUDIO_BUFFER_API_KEY"),_safe_id(_env("STUDIO_BUFFER_ORGANIZATION_ID"), "Buffer organization ID")


def _gql(query: str, variables: dict[str,Any], *, token: str, write: bool = False) -> dict[str,Any]:
    body,_ = _request("POST",_BUFFER_API,token=token,
                      obj={"query":query,"variables":variables},write=write)
    # GraphQL top-level errors could be field-resolution failures after a mutation.
    # Never call this a definitive rejected post unless typed MutationError is returned.
    if body.get("errors") or not isinstance(body.get("data"),dict):
        raise TransportError("Buffer GraphQL did not return a complete operation result.",
                             ambiguous=write)
    return body["data"]


_BUFFER_CHANNEL_QUERY = """query StudioChannels($input: ChannelsInput!) {
  channels(input: $input) {
    id name displayName service type organizationId
    isDisconnected isLocked isQueuePaused
    metadata {
      ... on InstagramMetadata { defaultToReminders }
      ... on TiktokMetadata { defaultToReminders }
    }
  }
}"""


def _buffer_channels(token: str, org: str) -> list[dict[str,Any]]:
    data = _gql(_BUFFER_CHANNEL_QUERY,{"input":{"organizationId":org}},token=token)
    rows = data.get("channels")
    if not isinstance(rows,list):
        raise TransportError("Buffer did not return channels.")
    result = []
    for row in rows:
        if not isinstance(row,dict) or row.get("service") not in ("instagram","tiktok"):
            continue
        if row.get("organizationId") != org:
            continue
        pf = INSTAGRAM if row["service"] == "instagram" else TIKTOK
        ch = _safe_id(row.get("id"),"Buffer channel ID")
        reason = None
        if row.get("isDisconnected") is not False:
            reason = "Channel is disconnected or connection status unknown."
        elif row.get("isLocked") is not False:
            reason = "Channel locked or lock status unknown."
        elif row.get("isQueuePaused") is not False:
            reason = "Channel queue paused or pause status unknown."
        elif pf == INSTAGRAM and row.get("type") not in ("business","account","page"):
            reason = "Instagram professional account required; personal profiles are reminder-only."
        elif not isinstance(row.get("metadata"),dict) or row["metadata"].get("defaultToReminders") is not False:
            reason = "Channel is reminder-only or automatic-publishing setting not confirmed."
        item = {"platform":pf,"account_id":ch,
                "label":str(row.get("name") or row.get("displayName") or ch),
                "provider":PROVIDERS[pf],"ready":reason is None}
        if reason:
            item["reason"] = reason
        result.append(item)
    return result


def _placeholder(platform: str, reason: str) -> dict[str,Any]:
    return {"platform":platform,"account_id":None,"label":"Not connected",
            "provider":PROVIDERS[platform],"ready":False,"reason":reason}


def accounts() -> list[dict[str,Any]]:
    """Return verified account names and destinations, never credentials."""
    result: list[dict[str,Any]] = []
    try:
        result.append(_youtube_channel(_youtube_token()))
    except TransportError as e:
        result.append(_placeholder(YOUTUBE,str(e)))
    try:
        token,org = _buffer_config()
        rows = _buffer_channels(token,org)
        for platform in (INSTAGRAM,TIKTOK):
            result.extend([r for r in rows if r["platform"] == platform] or
                          [_placeholder(platform,"No matching Buffer channel is connected.")])
    except TransportError as e:
        result.extend([_placeholder(platform,str(e)) for platform in (INSTAGRAM,TIKTOK)])
    return result


def _utc_when(value: Any, *, require_future: bool = False) -> str:
    if not isinstance(value,str) or "T" not in value or len(value)>48:
        raise TransportError("Use an ISO-8601 UTC timestamp.")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError:
        raise TransportError("Use an ISO-8601 UTC timestamp.") from None
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise TransportError("Use an explicit UTC schedule timestamp.")
    if require_future and parsed <= dt.datetime.now(dt.timezone.utc):
        raise TransportError("Scheduled time has passed; review and authorize a new time. Never publish immediately by accident.")
    return parsed.isoformat(timespec="milliseconds").replace("+00:00","Z")


def _minimum_approval_lead(when: str, seconds: int) -> None:
    # YouTube can publish an item immediately if publishAt becomes a past
    # timestamp. Keep a buffer longer than the longest single upload request.
    ts = dt.datetime.fromisoformat(when.replace("Z","+00:00"))
    if (ts-dt.datetime.now(dt.timezone.utc)).total_seconds() < seconds:
        raise TransportError("Schedule time is too close; review and authorize a time at least five minutes ahead.")


def _matches_time(actual: Any, expected: Any) -> bool:
    try:
        return _utc_when(actual)==_utc_when(expected)
    except TransportError:
        return False


def _validated_manifest(manifest: Mapping[str,Any], *, require_future: bool) -> dict[str,Any]:
    if not isinstance(manifest,Mapping):
        raise TransportError("Approved manifest must be an object.")
    pf = manifest.get("platform")
    if pf not in PROVIDERS:
        raise TransportError("Unsupported social destination.")
    account_id = _safe_id(manifest.get("account_id"),"destination account ID")
    title,caption = manifest.get("title"),manifest.get("caption")
    if not isinstance(title,str) or not title.strip() or len(title)>100:
        raise TransportError("Approved title must be 1–100 characters.")
    limits = {YOUTUBE:5000,INSTAGRAM:2200,TIKTOK:2200}
    if not isinstance(caption,str) or len(caption)>limits[pf]:
        raise TransportError(f"Approved caption exceeds {limits[pf]} characters or is missing.")
    digest = manifest.get("sha256")
    if not isinstance(digest,str) or not _SHA.fullmatch(digest):
        raise TransportError("Approved manifest must pin the exact media SHA-256.")
    when = _utc_when(manifest.get("when"),require_future=require_future)
    if require_future:
        _minimum_approval_lead(when, 300)
    if pf==YOUTUBE and require_future and type(manifest.get("made_for_kids")) is not bool:
        raise TransportError("Review and explicitly choose the YouTube made-for-kids audience declaration.")
    # Keep the submitted caption and title verbatim: don't silently edit approved content.
    result = {"platform":pf,"account_id":account_id,"title":title,"caption":caption,
              "when":when,"sha256":digest}
    if "made_for_kids" in manifest:
        if type(manifest["made_for_kids"]) is not bool:
            raise TransportError("YouTube audience declaration must be a boolean.")
        result["made_for_kids"] = manifest["made_for_kids"]
    return result


def _video(path: str | Path, digest: str) -> bytes:
    p = Path(path)
    if p.suffix.lower()!=".mp4" or not p.is_file():
        raise TransportError("Approved artifact must be an existing MP4.")
    try:
        with p.open("rb") as f:
            data = f.read(MAX_BYTES+1)
    except OSError:
        raise TransportError("Could not read approved MP4.") from None
    if not data or len(data)>MAX_BYTES:
        raise TransportError("Approved MP4 exceeds the safe 100 MiB single-upload limit or is empty.")
    if hashlib.sha256(data).hexdigest()!=digest:
        raise TransportError("Video no longer matches the reviewed SHA-256. Re-review before posting.")
    # ISO base media files have an ftyp box; do not pass obviously wrong content.
    if len(data)<12 or data[4:8]!=b"ftyp":
        raise TransportError("Artifact is not an MP4 container.")
    return data


def _youtube_location(value: Any) -> str:
    try:
        u = _api_url(value,frozenset(("www.googleapis.com","youtube.googleapis.com")))
        args = urllib.parse.parse_qs(u.query)
        if u.path!="/upload/youtube/v3/videos" or not args.get("upload_id"):
            raise TransportError("Unsafe resumable-upload session rejected.")
        return value
    except (TransportError,AttributeError,TypeError,ValueError):
        raise TransportError("Unexpected YouTube resumable-upload URL; no video bytes sent.") from None


def _youtube_receipt(manifest: dict[str,Any], body: dict[str,Any]) -> dict[str,Any]:
    remote = body.get("id")
    if not isinstance(remote,str) or not _ID_PATTERN.fullmatch(remote):
        raise TransportError("YouTube accepted the upload request but gave no usable video ID; reconcile manually.",
                             ambiguous=True)
    receipt = {"provider":PROVIDERS[YOUTUBE],"remote_id":remote,"status":"submitted_needs_review"}
    snippet,status = body.get("snippet"),body.get("status")
    if not isinstance(snippet,dict) or snippet.get("channelId")!=manifest["account_id"]:
        receipt["reason"]="YouTube returned a different or unverified destination; review remote item."
        return receipt
    status = status if isinstance(status,dict) else {}
    if status.get("uploadStatus") in ("rejected","failed","deleted"):
        receipt["status"]="failed"
    elif status.get("privacyStatus")=="public" and status.get("uploadStatus")=="processed":
        receipt.update(status="published",external_url="https://www.youtube.com/watch?v="+remote)
    elif status.get("privacyStatus")=="private" and _matches_time(status.get("publishAt"),manifest["when"]):
        receipt["status"]="scheduled"
    elif status.get("privacyStatus")=="private" and status.get("uploadStatus")=="uploaded":
        receipt["status"]="processing"
    else:
        receipt["reason"]="Schedule or public status not confirmed by YouTube; do not resubmit."
    return receipt


def _submit_youtube(raw: bytes, manifest: dict[str,Any]) -> dict[str,Any]:
    token = _youtube_token()
    verified = _youtube_channel(token)
    if verified["account_id"]!=manifest["account_id"]:
        raise TransportError("Authorized YouTube channel no longer matches the approved destination.")
    metadata = {"snippet":{"title":manifest["title"],"description":manifest["caption"],"categoryId":"23"},
                "status":{"privacyStatus":"private","publishAt":manifest["when"],"containsSyntheticMedia":True}}
    if "made_for_kids" in manifest:
        metadata["status"]["selfDeclaredMadeForKids"]=manifest["made_for_kids"]
    # Initialization creates a resumable session but no video yet. The actual
    # body upload below is the one potentially creating a published/scheduled item.
    _minimum_approval_lead(manifest["when"], 270)
    _,hdr = _request("POST",_YT_RESUMABLE,token=token,obj=metadata,
                     headers={"X-Upload-Content-Type":"video/mp4",
                              "X-Upload-Content-Length":str(len(raw))})
    loc = _youtube_location(hdr.get("Location") or hdr.get("location"))
    _minimum_approval_lead(manifest["when"], 240)
    body,_ = _request("PUT",loc,token=token,data=raw,
                      headers={"Content-Type":"video/mp4","Content-Length":str(len(raw))},
                      timeout=180,write=True)
    return _youtube_receipt(manifest,body)


def _b64(value: str) -> str:
    return base64.b64encode(value.encode("utf-8")).decode("ascii")


def _buffer_upload(raw: bytes, token: str, org: str) -> str:
    # Official December 2026 upload service, direct one-request tus extension.
    # A failed upload may leave an unattached asset but cannot publish content.
    body,_ = _request("POST",_BUFFER_UPLOAD,token=token,data=raw,
        headers={"Tus-Resumable":"1.0.0","Content-Type":"application/offset+octet-stream",
                 "Upload-Length":str(len(raw)),
                 "Upload-Metadata":f"filename {_b64('studio-video.mp4')},organizationId {_b64(org)}"},
        timeout=180)
    if body.get("status")!="ready" or body.get("type")!="video":
        raise TransportError("Buffer did not confirm a ready uploaded video. Nothing was scheduled.")
    return _safe_id(body.get("id"),"Buffer video asset ID")


_BUFFER_CREATE_QUERY = """mutation StudioSchedule($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess {
      post { id channelId dueAt status schedulingType externalLink }
    }
    ... on MutationError { message }
  }
}"""
_BUFFER_CHECK_QUERY = """query StudioPost($input: PostInput!) {
  post(input: $input) { id channelId dueAt status schedulingType externalLink }
}"""


def _external_buffer_link(value: Any, platform: str) -> str | None:
    if not isinstance(value,str):
        return None
    hosts = {"www.instagram.com","instagram.com"} if platform==INSTAGRAM else {"www.tiktok.com","tiktok.com"}
    try:
        u = urllib.parse.urlsplit(value)
        if u.scheme=="https" and u.hostname in hosts and not u.username and not u.password and u.port in (None,443):
            return value
    except ValueError:
        pass
    return None


def _buffer_receipt(manifest: dict[str,Any], post: Any) -> dict[str,Any]:
    if not isinstance(post,dict) or not isinstance(post.get("id"),str) or not _ID_PATTERN.fullmatch(post["id"]):
        raise TransportError("Buffer did not confirm a usable post ID; reconcile before any retry.",
                             ambiguous=True)
    receipt = {"provider":"buffer","remote_id":post["id"],"status":"submitted_needs_review"}
    if post.get("channelId")!=manifest["account_id"]:
        receipt["reason"]="Buffer returned a different or unverified destination; reconcile remote item."
        return receipt
    if post.get("schedulingType")!="automatic":
        receipt["reason"]="Buffer returned reminder/unknown scheduling rather than automatic."
        return receipt
    if post.get("status")=="sent":
        receipt["status"]="published"
        if external:=_external_buffer_link(post.get("externalLink"),manifest["platform"]):
            receipt["external_url"]=external
    elif post.get("status")=="error":
        receipt["status"]="failed"
    elif post.get("status")=="scheduled" and _matches_time(post.get("dueAt"),manifest["when"]):
        receipt["status"]="scheduled"
    elif post.get("status")=="sending":
        receipt["status"]="processing"
    else:
        receipt["reason"]="Provider did not confirm the exact approved automatic schedule; reconcile without retry."
    return receipt


def _submit_buffer(raw: bytes, manifest: dict[str,Any]) -> dict[str,Any]:
    token,org = _buffer_config()
    channels = _buffer_channels(token,org)
    if not any(c["account_id"]==manifest["account_id"] and c["platform"]==manifest["platform"] and c["ready"] for c in channels):
        raise TransportError("Approved Buffer destination is not connected and eligible for automatic scheduling.")
    asset = _buffer_upload(raw,token,org)
    # Don't silently shift a missed time to the next available slot.
    _minimum_approval_lead(manifest["when"], 60)
    pf = manifest["platform"]
    meta = {"instagram":{"type":"reel","shouldShareToFeed":True,"isAiGenerated":True}} if pf==INSTAGRAM else {"tiktok":{"isAiGenerated":True}}
    inp = {"text":manifest["caption"],"channelId":manifest["account_id"],
           "schedulingType":"automatic","mode":"customScheduled","dueAt":manifest["when"],
           "assets":[{"video":{"id":asset}}],"metadata":meta,"aiAssisted":True,
           "needsApproval":False,"saveToDraft":False,"tagIds":[]}
    data = _gql(_BUFFER_CREATE_QUERY,{"input":inp},token=token,write=True)
    result = data.get("createPost")
    if isinstance(result,dict) and "message" in result and not result.get("post"):
        # Explicit provider rejection; not a transient/ambiguous network fault.
        # Never echo provider messages potentially containing personal/auth data.
        raise TransportError("Buffer explicitly rejected the scheduling request. Check the connected account and schedule limits.")
    return _buffer_receipt(manifest,result.get("post") if isinstance(result,dict) else None)


def submit(path: str | Path, manifest: Mapping[str,Any]) -> dict[str,Any]:
    """Upload/schedule an already-approved immutable manifest. Never retries."""
    m = _validated_manifest(manifest,require_future=True)
    raw = _video(path,m["sha256"])
    return _submit_youtube(raw,m) if m["platform"]==YOUTUBE else _submit_buffer(raw,m)


def check(manifest: Mapping[str,Any], receipt: Mapping[str,Any]) -> dict[str,Any]:
    """Read-only reconciliation by provider ID; never create or re-send a post."""
    m = _validated_manifest(manifest,require_future=False)
    if not isinstance(receipt,Mapping) or receipt.get("provider")!=PROVIDERS[m["platform"]]:
        raise TransportError("Saved receipt does not match approved provider.")
    remote = _safe_id(receipt.get("remote_id"), "remote post ID")
    if m["platform"]==YOUTUBE:
        token = _youtube_token()
        if _youtube_channel(token)["account_id"]!=m["account_id"]:
            raise TransportError("Authorized YouTube channel does not match saved destination.")
        data,_ = _request("GET",_query(_YT_API+"/videos",{"id":remote,"part":"snippet,status"}),token=token)
        items = data.get("items")
        if not isinstance(items,list) or len(items)!=1 or not isinstance(items[0],dict) or items[0].get("id")!=remote:
            return {**receipt,"status":"submitted_needs_review","reason":"YouTube item not found; do not resubmit without reconciliation."}
        return _youtube_receipt(m,items[0])
    token,org = _buffer_config()
    channels = _buffer_channels(token,org)
    if not any(c["account_id"]==m["account_id"] and c["platform"]==m["platform"] for c in channels):
        raise TransportError("Buffer destination does not match saved account.")
    body = _gql(_BUFFER_CHECK_QUERY,{"input":{"id":remote}},token=token)
    post = body.get("post")
    if not isinstance(post,dict) or post.get("id")!=remote:
        return {**receipt,"status":"submitted_needs_review","reason":"Buffer item not found; do not resubmit without reconciliation."}
    return _buffer_receipt(m,post)
