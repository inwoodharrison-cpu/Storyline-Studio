"""Buffer-compatible publication planning. No publication calls occur in V0.1.

The provider transport is intentionally separate from the local review queue.
A future authorised connection must validate exact account/channel IDs and
reconcile remote receipts before enabling scheduling. This module prepares
the documented mutation inputs without inventing channel or asset IDs.
"""
from __future__ import annotations
from datetime import datetime,timezone

SERVICES={"instagram_reels":"instagram","tiktok":"tiktok","youtube_shorts":"youtube"}
def build_post_input(episode,platform,channel_id=None,asset_id=None,when=None,draft=True):
    if platform not in SERVICES:raise ValueError("Unsupported platform.")
    if not episode.get("approval") or episode["approval"].get("decision")!="approved" or not episode.get("render"):
        raise ValueError("Approve the registered render first.")
    title=str(episode["title"]).strip()[:95]
    text=(title+"\nOriginal absurd-comedy animation. #comedy #animation #shorts")[:1800]
    service=SERVICES[platform]
    fields={"channelId":channel_id,"text":text,"schedulingType":"automatic","mode":"customScheduled",
            "dueAt":when,"assets":[{"video":{"id":asset_id}}],"aiAssisted":True,"needsApproval":False,"saveToDraft":draft}
    if service=="instagram":
        fields["metadata"]={"instagram":{"type":"reel","shouldShareToFeed":True,"isAiGenerated":True}}
    elif service=="tiktok":
        fields["metadata"]={"tiktok":{"isAiGenerated":True}}
    else:
        fields["metadata"]={"youtube":{"type":"short","categoryId":"23","title":title+"", "isAiGenerated":True}}
    return fields

def plan(episode):
    schedule=episode.get("schedule") or {}
    platforms=[p for p in schedule.get("platforms",[]) if p in SERVICES]
    results=[{"platform":p,"input":build_post_input(episode,p,when=schedule.get("when"),draft=True),
              "blocked":["Authenticate approved Buffer account and select exact channel.",
                         "Upload verified full-quality local asset and obtain real asset ID.",
                         "Confirm platform-specific automatic publishing eligibility."],
              "status":"not_connected"} for p in platforms]
    return {"status":"local_plan_only","live_posted":False,"drafts":results,
            "note":"Provider-compatible request shape for review. Null IDs are intentional: no account or asset has been invented. Nothing has been submitted."}
