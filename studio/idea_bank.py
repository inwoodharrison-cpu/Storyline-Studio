"""Robin's idea bank: openings found by the researcher and marked by the reviewer,
kept on the site so the next agent always has something waiting.
"""
import json
from pathlib import Path

from studio import chains
from studio.engine import utc_now

ROOM = 60


class Bank:
    def __init__(self, data):
        self.path = Path(data) / "idea-bank.json"

    def rows(self):
        try:
            return json.loads(self.path.read_text(encoding="utf8"))
        except (OSError, ValueError):
            return []

    def _save(self, rows):
        fresh = self.path.with_suffix(".part")
        fresh.write_text(json.dumps(rows), encoding="utf8")
        fresh.replace(self.path)

    def fresh(self, used):
        """Ideas not made yet, best first. Unmarked ones count as average."""
        from studio.ideas import _same_subject
        rows = [r for r in self.rows() if not any(_same_subject(r["idea"], u) for u in used)]
        return sorted(rows, key=lambda r: -(r["mark"] if r.get("mark") is not None else 5))

    def add(self, found, used=()):
        """Keep new openings and update marks. Returns how many are new."""
        from studio.ideas import _same_subject
        rows, new = self.fresh(used), 0
        for r in found if isinstance(found, list) else []:
            if not isinstance(r, dict) or r.get("world") not in chains.WORLDS or r.get("thing") not in chains.THINGS:
                continue
            mistake = " ".join(str(r.get("mistake") or "").split())[:120]
            if len(mistake.split()) < 3:
                continue
            idea = chains.premise(mistake, r["world"])
            mark = r.get("mark")
            mark = max(0., min(10., float(mark))) if isinstance(mark, (int, float)) and not isinstance(mark, bool) else None
            same = next((x for x in rows if x["idea"] == idea), None)
            if same:
                same["mark"] = mark if mark is not None else same.get("mark")
            elif not any(_same_subject(idea, x) for x in [*used, *(x["idea"] for x in rows)]):
                rows.append({"idea": idea, "thing": r["thing"], "mistake": mistake, "world": r["world"], "mark": mark, "at": utc_now()})
                new += 1
        rows = [r for r in rows if r.get("mark") is None or r["mark"] >= 4]
        self._save(sorted(rows, key=lambda r: -(r["mark"] if r.get("mark") is not None else 5))[:ROOM])
        return new
