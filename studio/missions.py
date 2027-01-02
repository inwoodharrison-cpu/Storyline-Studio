"""Rolling missions for each agent, counted only from recorded work.

Finishing a target sets the next, larger one. Nothing here awards XP or
invents progress; a blocked mission says what it is waiting for.
"""
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo

TARGETS = (1, 3, 5, 10, 20, 35, 50, 75, 100, 150, 250, 500)

# One, then many.
MISSIONS = {
    "research": ("Study one thing that works", "Study {n} things that work"),
    "writer": ("Write a script", "Write {n} scripts"),
    "storyboard": ("Storyboard a video shot by shot", "Storyboard {n} videos shot by shot"),
    "reviewer": ("Check a script before filming", "Check {n} scripts before filming"),
    "renderer": ("Film a video", "Film {n} videos"),
    "scheduler": ("Pick a posting day for a video", "Pick a posting day for {n} videos"),
    "publisher": ("Get the first video posted", "Get {n} videos posted"),
    "analytics": ("Get the views for one post", "Get the views for {n} posts"),
}


def label(agent, n):
    return MISSIONS[agent][n > 1].format(n=n)


DAILY_MIN, BONUS_AT, BONUS_XP = 5, 10, 50


def uk_day_bounds(now=None):
    tz=ZoneInfo("Europe/London")
    day=(now or datetime.now(timezone.utc)).astimezone(tz).date()
    start=datetime.combine(day,time.min,tzinfo=tz).astimezone(timezone.utc)
    end=datetime.combine(day+timedelta(days=1),time.min,tzinfo=tz).astimezone(timezone.utc)
    iso=lambda t:t.isoformat(timespec="seconds").replace("+00:00","Z")
    return iso(start),iso(end)


def approved_today(c,now=None):
    """Actual final owner approvals on the London calendar day (also during BST)."""
    start,end=uk_day_bounds(now)
    return c.execute("SELECT COUNT(DISTINCT episode_id) FROM events WHERE agent='owner' AND action='approval' "
                     "AND message LIKE '%approved%' AND created_at>=? AND created_at<? "
                     "AND episode_id IN (SELECT id FROM episodes WHERE approval LIKE '%\"approved\"%')",(start,end)).fetchone()[0]


def counts(store):
    from studio import kit, notes
    kit.init(store)
    notes.init(store)
    with store.connect() as c:
        def one(sql):
            return c.execute(sql).fetchone()[0]

        def done(agent, action):
            return c.execute("SELECT COUNT(DISTINCT episode_id) FROM events WHERE agent=? AND action=? AND status='complete'",
                             (agent, action)).fetchone()[0]
        return {
            "research": one("SELECT COUNT(*) FROM sources"),
            "writer": done("writer", "script"),
            "storyboard": done("storyboard", "storyboard"),
            "reviewer": done("reviewer", "review"),
            "renderer": done("renderer", "render_recorded"),
            # Posting by hand counts the same as posting through a connected account.
            "scheduler": one("SELECT COUNT(*) FROM (SELECT episode_id FROM post_plan UNION SELECT episode_id FROM posted "
                             "UNION SELECT episode_id FROM events WHERE agent='scheduler' AND action='schedule' AND status='complete')"),
            "publisher": one("SELECT COUNT(*) FROM (SELECT episode_id FROM social_jobs WHERE status='published' UNION SELECT episode_id FROM posted)"),
            "analytics": one("SELECT COUNT(DISTINCT episode_id) FROM posted WHERE views IS NOT NULL") + one("SELECT COUNT(*) FROM metric_posts"),
        }


def board(store, *, worker_seen=None, social_on=False):
    waiting = {
        "renderer": "" if worker_seen is not None and worker_seen < 120 else "Waiting for the render worker on your PC.",
        "scheduler": "Waiting for you to approve a video.",
        "publisher": "" if social_on else "Waiting for you to post an approved video.",
        "analytics": "Waiting for the first published post.",
    }
    with store.connect() as c:
        today = approved_today(c)
    goal = DAILY_MIN if today < DAILY_MIN else BONUS_AT
    rows = [{"agent": "studio", "label": f"Today: {goal} videos approved" + (f" for +{BONUS_XP} XP" if goal == BONUS_AT else ""),
             "progress": min(today, goal), "target": goal, "completed_missions": int(today >= DAILY_MIN) + int(today >= BONUS_AT),
             "blocker": "" if today >= BONUS_AT else "Counts the videos you approve."}]
    for agent, count in counts(store).items():
        passed = [t for t in TARGETS if count >= t]
        target = next((t for t in TARGETS if count < t), TARGETS[-1])
        rows.append({"agent": agent, "label": label(agent, target), "progress": min(count, target),
                     "target": target, "completed_missions": len(passed),
                     "blocker": waiting.get(agent, "") if count < target else ""})
    return rows
