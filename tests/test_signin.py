import base64
import unittest
from unittest import mock

from fastapi.testclient import TestClient

import server
from studio import signin

HTML = {"accept": "text/html"}


class SignInTest(unittest.TestCase):
    def setUp(self):
        for p in (mock.patch.object(server, "SECRET", "a-long-test-password"), mock.patch.dict(signin.wrong, clear=True)):
            p.start()
            self.addCleanup(p.stop)
        self.c = TestClient(server.app, base_url="https://testserver", follow_redirects=False)

    def test_page_instead_of_a_popup(self):
        r = self.c.get("/game", headers=HTML)
        self.assertEqual(r.status_code, 401)
        self.assertNotIn("www-authenticate", r.headers)
        self.assertIn('name="password"', r.text)
        self.assertEqual(self.c.get("/api/game-state").status_code, 401)

    def test_right_password_is_remembered(self):
        r = self.c.post("/sign-in", data={"password": " a-long-test-password ", "to": "/game"}, headers={"origin": "https://testserver"})
        self.assertEqual((r.status_code, r.headers["location"]), (303, "/game"))
        cookie = r.headers["set-cookie"].lower()
        for word in ("httponly", "secure", "samesite=lax", "max-age=31536000"):
            self.assertIn(word, cookie)
        self.assertNotIn("a-long-test-password", cookie)
        self.assertEqual(self.c.get("/game", headers=HTML).status_code, 200)
        self.assertEqual(self.c.get("/api/game-state").status_code, 200)
        with mock.patch.object(server, "SECRET", "a-new-long-password"):
            self.assertEqual(self.c.get("/api/game-state").status_code, 401)

    def test_wrong_and_forged(self):
        self.assertIn("not right", self.c.post("/sign-in", data={"password": "nope"}).text)
        for bad in ("9999999999.abc", "1.", "x", "9999999999.\u00e9"):
            self.assertEqual(self.c.get("/api/game-state", headers={"cookie": f"storyline={bad}".encode()}).status_code, 401)
        self.assertEqual(self.c.post("/sign-in", data={"password": "a-long-test-password"}, headers={"origin": "https://evil.example"}).status_code, 403)
        for _ in range(12):
            r = self.c.post("/sign-in", data={"password": "nope"})
        self.assertEqual(r.status_code, 429)
        self.assertEqual(self.c.post("/sign-in", data={"password": "a-long-test-password"}).status_code, 429)

    def test_only_this_site(self):
        for to in ("//evil.example", "https://evil.example", "/\\evil.example", "/a//..\r\nx"):
            r = self.c.post("/sign-in", data={"password": "a-long-test-password", "to": to})
            self.assertEqual(r.headers["location"], "/game")

    def test_the_pc_still_gets_in(self):
        h = {"authorization": "Basic " + base64.b64encode(b"studio:a-long-test-password").decode()}
        self.assertEqual(self.c.get("/api/game-state", headers=h).status_code, 200)
        self.assertIn("storyline=", self.c.get("/game", headers={**h, **HTML}).headers.get("set-cookie", ""))


if __name__ == "__main__":
    unittest.main()
