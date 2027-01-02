"""No network or real device is contacted in these tests."""
import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from studio import push
from studio.engine import WorkflowError

@unittest.skipUnless(push.available(),"Optional pywebpush not installed")
class PushTests(unittest.TestCase):
    def setUp(self):
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup)
        self.public=push.b64(ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint))
        self.now=100000.;self.sends=[];self.code=201
        def send(sub,body):
            self.sends.append((sub,body));return self.code
        self.store=push.PushStore(Path(self.folder.name),send=send,clock=lambda:self.now)
        self.sub=self.fixture()
    def fixture(self,n=1):
        return {"endpoint":f"https://web.push.apple.com/QBqH9Oz-{n}","keys":{"p256dh":self.public,"auth":push.b64(b"1234567890123456")}}
    def test_opt_in_private_key_persistent_and_no_old_alerts(self):
        self.assertFalse(self.store.has_devices())
        self.assertFalse(self.store.key.exists())
        self.store.tick([{"id":3,"kind":"batch"}]);self.assertEqual(self.sends,[])
        result=self.store.subscribe(self.sub,10);self.assertTrue(result["subscribed"])
        key=self.store.public_key()
        self.assertEqual(push.PushStore(self.store.folder).public_key(),key)
        self.assertNotIn("endpoint",result)
        self.store.tick([{"id":10,"kind":"batch"},{"id":11,"kind":"review","body":"Private unpublished story"}])
        self.assertEqual(len(self.sends),1)
        self.assertNotIn("Private unpublished story",json.dumps(self.sends[0][1]))
        self.assertEqual(self.store.status(self.sub["endpoint"])["state"],"accepted")
        self.store.tick([{"id":11,"kind":"review"}]);self.assertEqual(len(self.sends),1)
    def test_retry_backoff_and_expired_device(self):
        self.store.subscribe(self.sub,0);self.code=429
        self.store.tick([{"id":1,"kind":"review"}])
        self.assertEqual(self.store.status(self.sub["endpoint"])["state"],"retry_pending")
        self.store.tick([{"id":1,"kind":"review"}]);self.assertEqual(len(self.sends),1)
        self.now+=120;self.code=201
        self.store.tick([{"id":1,"kind":"review"}]);self.assertEqual(len(self.sends),2)
        self.code=410;self.store.tick([{"id":2,"kind":"batch"}]);self.assertFalse(self.store.status(self.sub["endpoint"])["subscribed"])
    def test_invalid_endpoint_keys_and_rate_limit(self):
        for url in ["https://evil.invalid/foo/bar","http://fcm.googleapis.com/a/b","https://fcm.googleapis.com.evil.invalid/a/b","https://user@fcm.googleapis.com/a/b","https://fcm.googleapis.com:8443/a/b"]:
            with self.assertRaises(WorkflowError):self.store.subscribe({**self.sub,"endpoint":url},0)
        with self.assertRaises(WorkflowError):self.store.subscribe({**self.sub,"keys":{"p256dh":"abc","auth":"bad"}},0)
        self.store.subscribe(self.sub,0)
        self.assertEqual(self.store.test(self.sub["endpoint"])["state"],"accepted")
        with self.assertRaises(WorkflowError):self.store.test(self.sub["endpoint"])
        self.store.unsubscribe(self.sub["endpoint"]);self.assertFalse(self.store.has_devices())
    def test_device_count_bounded_and_permanent_rejection_no_automatic_loop(self):
        for n in range(5):self.store.subscribe(self.fixture(n),0)
        with self.assertRaises(WorkflowError):self.store.subscribe(self.fixture(7),0)
        self.code=403;self.store.tick([{"id":1,"kind":"batch"}])
        self.assertEqual(len(self.sends),5)
        self.now+=9999;self.store.tick([{"id":1,"kind":"batch"}]);self.assertEqual(len(self.sends),5)
    def test_real_webpush_encryption_no_redirect_and_no_plaintext(self):
        from requests import Response
        self.store.subscribe(self.sub,0)
        r=Response();r.status_code=201;r._content=b"";r.url=self.sub["endpoint"]
        with patch("requests.sessions.Session.request",return_value=r) as http:
            status=self.store._webpush(self.sub,{"title":"Storyline","body":"test plain payload","tag":"test"})
        self.assertEqual(status,201)
        kwargs=http.call_args.kwargs
        self.assertFalse(kwargs["allow_redirects"]);self.assertEqual(kwargs["timeout"],5)
        self.assertNotIn(b"test plain payload",kwargs["data"])
        self.assertEqual(kwargs["headers"]["content-encoding"],"aes128gcm")
        self.assertTrue(kwargs["headers"]["authorization"].lower().startswith("vapid"))

if __name__=="__main__":unittest.main()
