import math
import unittest

from studio import cutting, devices


def words(line, fps=24, pace=.34):
    out, at = [], 0
    for w in line.split():
        out.append([w, int(at * fps), int((at + pace) * fps)])
        at += pace + (.18 if w[-1] in ".,?!" else 0)
    return out, at + .4


class CuttingTest(unittest.TestCase):
    LINES = ("If you leave your phone in a meeting and it's sat in your chair the next morning, just say good morning.",
             "Don't laugh in front of the team. Two of them have already made it a coffee.",
             "By Thursday it'll have hired nine more, all cheese, and you'll be on lates.", "Too short.")

    def test_joins_fall_on_words_and_breathe(self):
        for n, line in enumerate(self.LINES):
            w, seconds = words(line)
            at = [0, *cutting.lengths(w, seconds, 24, n == 0), seconds]
            long = [b - a for a, b in zip(at, at[1:])]
            if n == 0:
                self.assertTrue(2.5 <= long[0] <= 4.2, long)
            if len(long) > 1:
                self.assertGreaterEqual(min(long), .85)
                self.assertLessEqual(max(long[1:] if n == 0 else long), 2.6)
                ends = {round(e / 24, 2) for _, _, e in w}
                self.assertTrue(all(any(abs(a - e) < .03 for e in ends) for a in at[1:-1]), at)
            if len(long) > 2:
                self.assertGreater(max(long) - min(long), .08)

    def test_a_cut_must_change_something(self):
        wide, near, side = ((0, -4, 1), (0, 0, 1), 45, 0), ((0, -1.6, 1), (0, 0, 1), 48, 0), ((.6, -4, 1), (0, 0, 1), 45, 0)
        self.assertEqual(cutting.joins([wide, near]), ["cut"])
        self.assertEqual(cutting.joins([wide, side]), ["glide"])
        self.assertEqual(cutting.joins([wide, near, wide]), ["cut", "cut"])

    def test_glide_is_smooth_and_never_passes_through(self):
        a, b = ((0, -4, 1), (0, 0, 1), 45, 0), ((3, 1, 1.4), (0, 0, 1.1), 60, 4)
        path = [cutting.between(a, b, k / 40) for k in range(41)]
        for x, y in ((path[0], a), (path[-1], b)):
            self.assertTrue(all(abs(p - q) < 1e-6 for p, q in zip(x[0], y[0])))
        self.assertGreater(min(math.dist(p[0], p[1]) for p in path), 2.9)
        step = [math.dist(p[0], q[0]) for p, q in zip(path, path[1:])]
        self.assertLess(max(abs(p - q) for p, q in zip(step, step[1:])), .04)

    def test_the_opening_flies_in(self):
        near = ((.3, -4, 1.3), (0, 0, 1), 45, 0)
        path = [cutting.flight(near, k / 10, 3.4) for k in range(35)]
        self.assertTrue(all(abs(p - q) < 1e-3 for p, q in zip(path[-1][0], near[0])))
        away = [math.dist(p[0], p[1]) for p in path]
        self.assertGreater(away[0], away[-1] * 2.4)
        self.assertEqual(away, sorted(away, reverse=True))
        self.assertLess(away[-2] - away[-1], .02)  # lands softly

    def test_the_camera_never_stops(self):
        far = [cutting.push(k / 24, 0, 1.5) for k in range(37)]
        self.assertEqual(far, sorted(far, reverse=True))
        self.assertGreater(far[0] - far[-1], .1)

    def test_screens_say_only_what_was_written(self):
        self.assertIsNone(devices.clean({"app": "chat", "messages": []}))
        s = devices.clean({"app": "chat", "name": "Flat 4", "messages": [{"from": "You", "text": "<b>I'll do it</b> " * 9}], "time": "9:41"})
        self.assertEqual((s["messages"][0]["from"], s["time"]), ("me", "09:41"))
        self.assertLessEqual(len(s["messages"][0]["text"]), devices.LIMIT)
        self.assertEqual(devices.guess("She'll say, 'Is it the phone again?' and hang up.")["messages"][0]["text"], "Is it the phone again?")


if __name__ == "__main__":
    unittest.main()
