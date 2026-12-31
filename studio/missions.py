"""Rolling missions for each agent, counted only from recorded work.

Finishing a target sets the next, larger one. Nothing here awards XP or
invents progress; a blocked mission says what it is waiting for.
"""
TARGETS = (1, 3, 5, 10, 20, 35, 50, 75, 100, 150, 250, 500)

MISSIONS = {
    "research": "Gather {n} source observations to make the videos sharper",
    "writer": "Write {n} episode scripts",
    "storyboard": "Storyboard {n} episodes shot by shot",
    "reviewer": "Quality-check {n} scripts before they are filmed",
    "renderer": "Deliver {n} finished videos for review",
    "scheduler": "Schedule {n} approved videos for release",
    "publisher": "Publish {n} approved videos to socials",
    "analytics": "Record results for {n} posts to improve the next ones",
}


DAILY_MIN, BONUS_AT, BONUS_XP = 5, 10, 50


def approved_today(c):
    """Videos the owner approved today (UTC, which is UK time in winter)."""
    return c.execute("SELECT COUNT(DISTINCT episode_id) FROM events WHERE agent='owner' AND action='approval' "
                     "AND message LIKE '%approved%' AND date(created_at)=date('now') "
                     "AND episode_id IN (SELECT id FROM episodes WHERE approval LIKE '%\"approved\"%')").fetchone()[0]


def counts(store):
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
            "scheduler": done("scheduler", "schedule"),
            "publisher": one("SELECT COUNT(*) FROM social_jobs WHERE status='published'"),
            "analytics": one("SELECT COUNT(*) FROM metric_posts"),
        }


def board(store, *, worker_seen=None, social_on=False):
    waiting = {
        "renderer": "" if worker_seen is not None and worker_seen < 120 else "Waiting for the render worker on your PC.",
        "scheduler": "Waiting for you to approve a video.",
        "publisher": "" if social_on else "Waiting for you to connect Instagram and TikTok and allow posting.",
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
        rows.append({"agent": agent, "label": MISSIONS[agent].format(n=target), "progress": min(count, target),
                     "target": target, "completed_missions": len(passed),
                     "blocker": waiting.get(agent, "") if count < target else ""})
    return rows
