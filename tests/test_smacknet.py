import unittest
from unittest import mock

from fastapi.testclient import TestClient

import server
from studio import smacknet


class InviteTest(unittest.TestCase):
    def setUp(self):
        self.patch = mock.patch.object(server, "SECRET", "test-pass")
        self.patch.start()
        self.client = TestClient(server.app)

    def tearDown(self):
        self.patch.stop()

    def test_invite_opens_the_game_and_nothing_else(self):
        self.assertEqual(self.client.get("/api/smack/invite").status_code, 401)
        self.assertEqual(self.client.get("/smackops/join/wrong").status_code, 403)
        joined = self.client.get("/smackops/join/" + smacknet.token("test-pass"), follow_redirects=False)
        self.assertEqual(joined.status_code, 303)
        self.assertIn(self.client.get("/smackops").status_code, (200, 503))
        for path in ("/game", "/api/smack/invite", "/api/game-state", "/api/walk", "/static/index.html"):
            self.assertEqual(self.client.get(path).status_code, 401, path)
        self.assertEqual(self.client.post("/api/walk/save", json={}).status_code, 401)

    def test_host_and_join_relay(self):
        cookie = {"cookie": smacknet.GUEST + "=" + smacknet.token("test-pass")}
        with self.client.websocket_connect("/ws/smack", headers=cookie) as host:
            host.send_json({"t": "host", "name": "H", "map": "skyline"})
            code = host.receive_json()["code"]
            with self.client.websocket_connect("/ws/smack", headers=cookie) as guest:
                guest.send_json({"t": "join", "code": code, "name": "G"})
                self.assertEqual(guest.receive_json()["t"], "joined")
                self.assertEqual(host.receive_json()["name"], "G")
                guest.send_json({"t": "d", "d": {"k": "p"}})
                self.assertEqual(host.receive_json(), {"t": "d", "from": 1, "d": {"k": "p"}})
                host.send_json({"t": "d", "d": 5})
                self.assertEqual(guest.receive_json(), {"t": "d", "d": 5})
            self.assertEqual(host.receive_json(), {"t": "gone", "id": 1})

    def test_quick_play_puts_everyone_together(self):
        cookie = {"cookie": smacknet.GUEST + "=" + smacknet.token("test-pass")}
        with self.client.websocket_connect("/ws/smack", headers=cookie) as first:
            first.send_json({"t": "quick", "name": "A"})
            code = first.receive_json()["code"]
            with self.client.websocket_connect("/ws/smack", headers=cookie) as second:
                second.send_json({"t": "quick", "name": "B"})
                self.assertEqual(second.receive_json()["code"], code)

    def test_strangers_are_refused(self):
        with self.assertRaises(Exception):
            with self.client.websocket_connect("/ws/smack") as ws:
                ws.receive_json()
