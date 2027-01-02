import hashlib
import json
import os
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from contextlib import closing

from studio.engine import Store
from studio import backup as B

class BackupTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        with patch.dict(os.environ,{"STUDIO_RENDER_ROOT":str(self.root/"renders")}):
            self.store=Store(self.root/"studio.sqlite3")
        self.store.render_root.mkdir()
        self.good=self.store.render_root/"ep-1"/"episode.mp4"
        self.good.parent.mkdir();self.good.write_bytes(b"fixture video bytes")
        self.sha=hashlib.sha256(self.good.read_bytes()).hexdigest()
    def tearDown(self):self.temp.cleanup()
    def add(self,path,sha=None):
        with self.store.connect(True) as c:
            return c.execute("INSERT INTO episodes(title,premise,source_ids,status,render,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                             ("Original script","Original premise","[]","rendered",json.dumps({"path":path,"bytes":self.good.stat().st_size,"sha256":sha or self.sha}),"now","now")).lastrowid
    def test_verified_missing_changed_and_unsafe_without_absolute_paths(self):
        self.add("ep-1/episode.mp4")
        self.add("ep-1/episode.mp4","f"*64)
        self.add("missing/episode.mp4")
        self.add(str(self.root/"outside.mp4"))
        self.add("../outside.mp4")
        self.add("C:\\private\\video.mp4")
        manifest=B.backup_manifest(self.store)
        self.assertEqual(manifest["video_records"],6)
        self.assertEqual(manifest["video_status_counts"],{"verified":1,"changed":1,"missing":1,"invalid_record":3})
        self.assertNotIn(str(self.root),json.dumps(manifest))
        self.assertEqual(manifest["videos"][0]["actual_sha256"],self.sha)
        self.assertEqual(manifest["observed_distinct_video_bytes"],self.good.stat().st_size)
        self.assertFalse(manifest["video_bytes_included"])
    def test_symlink_not_read_even_inside_root(self):
        p=self.store.render_root/"link.mp4"
        try:p.symlink_to(self.good)
        except OSError:self.skipTest("symlinks unavailable")
        self.add("link.mp4")
        self.assertEqual(B.backup_manifest(self.store)["videos"][0]["state"],"unsafe")
    def test_budget_reports_unchecked(self):
        self.add("ep-1/episode.mp4")
        with patch.object(B,"MAX_HASH_BYTES",0):
            self.assertEqual(B.backup_manifest(self.store)["videos"][0]["state"],"not_checked")
    def test_zip_verified_private_no_credentials_or_mp4_and_original_unmodified(self):
        ident=self.add("ep-1/episode.mp4")
        with self.store.connect(True) as c:
            c.executescript("""CREATE TABLE world_writer_jobs(token TEXT PRIMARY KEY, issued REAL NOT NULL,state TEXT NOT NULL,episode_id INTEGER,error TEXT,lease_id TEXT,claimed_at REAL);
                CREATE TABLE world_writer_attempts(token TEXT NOT NULL,seq INTEGER NOT NULL,title TEXT,status TEXT,scores TEXT,reason TEXT,at TEXT,PRIMARY KEY(token,seq));
                CREATE TABLE world_batch_days(day TEXT PRIMARY KEY,target INTEGER NOT NULL,approved INTEGER NOT NULL);
                CREATE TABLE world_worker(id INTEGER PRIMARY KEY,seen REAL NOT NULL,writer INTEGER NOT NULL,renderer INTEGER NOT NULL);
                CREATE TABLE studio_autopilot(id INTEGER PRIMARY KEY,enabled INTEGER,render_preview INTEGER);
                CREATE TABLE social_jobs(id INTEGER PRIMARY KEY,status TEXT,error TEXT);
                INSERT INTO world_writer_jobs VALUES('live-secret-token-123456789',0,'claimed',NULL,NULL,'test-live-lease-secret',100);
                INSERT INTO world_writer_attempts VALUES('live-secret-token-123456789',1,'Candidate','rejected','{}','Review reason','now');
                INSERT INTO world_writer_attempts VALUES('orphan-secret-token',1,'Other candidate','rejected','{}','Other reason','now');
                INSERT INTO world_batch_days VALUES('2027-01-02',8,3);
                INSERT INTO world_worker VALUES(1,1,1,1);
                INSERT INTO studio_autopilot VALUES(1,1,1);
                INSERT INTO social_jobs VALUES(1,'submitting',NULL);""")
            c.execute("INSERT INTO render_job_attempts(episode_id,quality,voice_provider,status,started_at,updated_at) VALUES(?, 'full','world_edge','running','now','now')",(ident,))
        style=self.root/"style.json"
        style.write_text(json.dumps({"opener":"Watch this","language":"clean","world_story_enabled":True,"world_daily_target":8,"ask":False,"effort":"full","secret":"DO-NOT-EXPORT","greenlit":[1],"options":[{"text":"Look here","mark":9,"api_key":"DO-NOT-EXPORT"}]}))
        # A separate credentials/config file must never be opened or included.
        (self.root/"social-credentials.json").write_text("OTHER-SECRET")
        out=B.create_backup(self.store,style,self.root/"backup.zip")
        with zipfile.ZipFile(out) as z:
            self.assertEqual(set(z.namelist()),{"storyline.sqlite3","manifest.json","style.json"})
            self.assertIsNone(z.testzip())
            data=z.read("storyline.sqlite3")
            self.assertNotIn(b"live-secret-token-123456789",data)
            self.assertNotIn(b"orphan-secret-token",data)
            self.assertNotIn(b"test-live-lease-secret",data)
            manifest=json.loads(z.read("manifest.json"));clean=json.loads(z.read("style.json"))
            self.assertEqual(hashlib.sha256(data).hexdigest(),manifest["database"]["sha256"])
            self.assertEqual(manifest["videos"][0]["state"],"verified")
            self.assertNotIn("DO-NOT-EXPORT",json.dumps(clean))
            self.assertFalse(clean["world_story_enabled"]);self.assertTrue(clean["ask"])
            self.assertEqual(clean["effort"],"off")
            self.assertEqual(clean["world_daily_target"],8)
            self.assertEqual(clean["backup_approval_hints"]["greenlit"],[1])
            self.assertNotIn("greenlit",clean)
            restored=self.root/"restore.sqlite3";restored.write_bytes(data)
        with closing(sqlite3.connect(restored)) as c:
            self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            self.assertEqual(c.execute("SELECT state,lease_id,claimed_at FROM world_writer_jobs").fetchone(),("failed",None,None))
            self.assertEqual(c.execute("SELECT COUNT(*) FROM world_worker").fetchone()[0],0)
            self.assertEqual(c.execute("SELECT a.reason FROM world_writer_attempts a JOIN world_writer_jobs j ON a.token=j.token").fetchone()[0],"Review reason")
            self.assertEqual(c.execute("SELECT COUNT(*) FROM world_writer_attempts").fetchone()[0],2)
            self.assertEqual(c.execute("SELECT approved FROM world_batch_days").fetchone()[0],3)
            self.assertEqual(c.execute("SELECT enabled FROM studio_autopilot").fetchone()[0],0)
            self.assertEqual(c.execute("SELECT status FROM social_jobs").fetchone()[0],"needs_review")
            self.assertEqual(c.execute("SELECT status FROM render_job_attempts").fetchone()[0],"interrupted")
            self.assertEqual(c.execute("SELECT title FROM episodes").fetchone()[0],"Original script")
        with self.store.connect() as c:
            self.assertEqual(c.execute("SELECT token,state FROM world_writer_jobs").fetchone()[:],("live-secret-token-123456789","claimed"))
            self.assertEqual(c.execute("SELECT status FROM social_jobs").fetchone()[0],"submitting")
        self.assertTrue(self.good.is_file())
        with self.assertRaises(ValueError):B.create_backup(self.store,None,out)
    def test_briefs_and_caption_schema_backup_without_push_secrets(self):
        from studio import world_story,kit
        from studio.style import Style
        pipeline=world_story.Pipeline(self.store,Style(self.root))
        kit.init(self.store)
        item=pipeline.enqueue_brief({"text":"A delivery driver discovers doorbells change time.","request_id":"fixture-request"})
        self.assertEqual(item["state"],"queued")
        # Simulate legitimate separate private device storage without using any real endpoint.
        (self.root/"studio-push-private.pem").write_text("TEST-ONLY-PRIVATE-DEVICE-SECRET")
        out=B.create_backup(self.store,out_path=self.root/"brief.zip")
        with zipfile.ZipFile(out) as z:
            self.assertNotIn("studio-push-private.pem",z.namelist())
            data=z.read("storyline.sqlite3")
            self.assertNotIn(b"TEST-ONLY-PRIVATE-DEVICE-SECRET",data)
        restored=self.root/"restore-brief.sqlite3";restored.write_bytes(data)
        with closing(sqlite3.connect(restored)) as c:
            self.assertEqual(c.execute("SELECT state FROM world_briefs").fetchone()[0],"failed")
            self.assertEqual(c.execute("SELECT count(*) FROM post_captions").fetchone()[0],0)
        self.assertEqual(pipeline.briefs()["briefs"][0]["state"],"queued")
    def test_hot_wal_backup_includes_only_committed_progress(self):
        self.add("ep-1/episode.mp4")
        with closing(sqlite3.connect(self.store.path)) as writer:
            writer.execute("PRAGMA journal_mode=WAL")
            writer.execute("BEGIN IMMEDIATE")
            writer.execute("INSERT INTO episodes(title,premise,source_ids,status,created_at,updated_at) VALUES('uncommitted','x','[]','draft','now','now')")
            out=B.create_backup(self.store,out_path=self.root/"wal.zip")
            with zipfile.ZipFile(out) as z:
                self.assertEqual(json.loads(z.read("manifest.json"))["database_rows"]["episodes"],1)
            writer.rollback()
        with self.store.connect() as c:self.assertEqual(c.execute("SELECT COUNT(*) FROM episodes").fetchone()[0],1)

    def test_unknown_sensitive_schema_fails_closed(self):
        with self.store.connect(True) as c:c.execute("ALTER TABLE episodes ADD COLUMN api_token TEXT")
        with self.assertRaisesRegex(ValueError,"sensitive"):
            B.create_backup(self.store,out_path=self.root/"refuse.zip")
        self.assertFalse((self.root/"refuse.zip").exists())
    def test_wrong_style_path_fails(self):
        p=self.root/"not-style.json";p.write_text("{}")
        with self.assertRaises(ValueError):B.create_backup(self.store,p,self.root/"bad.zip")
        self.assertFalse((self.root/"bad.zip").exists())

if __name__=="__main__":unittest.main()
