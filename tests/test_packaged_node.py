import os
import importlib.util
from types import SimpleNamespace

from studio import world_render


def test_packaged_node_added_only_when_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", "base")
    monkeypatch.setattr(world_render.shutil, "which", lambda name: None)
    spec = SimpleNamespace(origin=str(tmp_path / "__init__.py"))
    monkeypatch.setattr(world_render.importlib.util, "find_spec", lambda name: spec)
    world_render.use_packaged_node()
    assert str(tmp_path) in os.environ["PATH"]
    monkeypatch.setenv("PATH", "base")
    monkeypatch.setattr(world_render.shutil, "which", lambda name: "/usr/bin/node")
    world_render.use_packaged_node()
    assert os.environ["PATH"] == "base"
