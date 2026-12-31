"""Local integration safety contracts; optional upstream checkout may be absent."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from studio import openmontage_local as adapter


class OpenMontageLocalTest(unittest.TestCase):
    def test_provider_and_publication_disabled(self):
        status=adapter.status()
        self.assertIs(status["publishing"],False)
        self.assertIs(status["provider_api"],False)
        self.assertEqual(status["license"],"AGPL-3.0")

    def test_explicit_approval_required_before_path_or_external_work(self):
        with self.assertRaisesRegex(ValueError,"Confirm"):
            adapter.trim_reviewed_clip("/not-existing","original.mp4","out.mp4",0,1)

    def test_job_directory_bounded_and_existing_output_protected(self):
        # A fresh installation and isolated STUDIO_DATA need not have a
        # project-local data directory. Exercise the actual boundary in a
        # temporary studio rather than touching the owner's data directory.
        with tempfile.TemporaryDirectory() as temp:
            studio=Path(temp)
            root=studio/"data"
            root.mkdir()
            with patch.object(adapter,"STUDIO",studio):
                with self.assertRaises(ValueError): adapter._asset(root,"../outside.mp4",output=True)
                output=root/"locked.mp4"
                output.write_bytes(b"do not overwrite")
                with self.assertRaises(ValueError): adapter._asset(root,output,output=True)
                self.assertEqual(output.read_bytes(),b"do not overwrite")

    @unittest.skipUnless(adapter.status()["available"],"Optional independently installed OpenMontage checkout not available")
    def test_real_upstream_catalog(self):
        result=adapter.catalog()
        self.assertEqual(result["revision"],adapter.PIN)
        self.assertEqual(len(result["pipelines"]),13)
        self.assertTrue(all(p["stage_count"]>0 for p in result["pipelines"]))
