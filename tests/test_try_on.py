import json
import os
import subprocess
import sys
from pathlib import Path
from threading import Event, Timer
from time import monotonic

import pytest
from PIL import Image

from wardrobe.services import try_on
from wardrobe.storage.database import Garment, GarmentStatus


@pytest.fixture
def renderer(monkeypatch):
    """Replaces the renderer by a short Python program and records its process."""
    popen, processes = subprocess.Popen, []

    def use(code):
        def start(command, **options):
            processes.append(popen([sys.executable, "-c", code], **options))
            return processes[-1]
        monkeypatch.setattr(try_on.subprocess, "Popen", start)
        return processes
    return use


@pytest.mark.parametrize("code, status", [("", GarmentStatus.DONE), ("raise SystemExit(3)", GarmentStatus.FAILED)])
def test_render_reports_the_exit_code(renderer, tmp_path, code, status):
    renderer(code)
    assert try_on.render(tmp_path, Event()) == status


def test_hanging_render_ends_at_the_time_limit(renderer, tmp_path, monkeypatch):
    processes = renderer("import time; time.sleep(60)")
    monkeypatch.setattr(try_on, "MAX_RENDER_SECONDS", 0)
    assert try_on.render(tmp_path, Event()) == GarmentStatus.FAILED
    assert processes[0].poll() is not None


def test_server_stop_ends_the_render_and_requeues_it(renderer, tmp_path):
    processes = renderer("import time; time.sleep(60)")
    stop = Event()
    Timer(0.2, stop.set).start()
    start = monotonic()
    assert try_on.render(tmp_path, stop) == GarmentStatus.PENDING
    assert monotonic() - start < 10
    assert processes[0].poll() is not None


@pytest.mark.parametrize("categories, shown", [
    (["shirt", "pants", "jacket", "shoes"], ["shirt", "pants"]),
    (["dress", "jacket"], ["dress"]),
    (["pants", "jacket"], ["pants", "jacket"]),
])
def test_jacket_does_not_replace_the_top(categories, shown):
    garments = [Garment(photo_path="x", category=category) for category in categories]
    assert [g.category for g in try_on.layers_for(garments)] == shown


def test_renderer_does_not_share_the_process_group_of_the_server(renderer, tmp_path, monkeypatch):
    # Ctrl+C reaches the whole group of the server.
    renderer("import os, sys; sys.exit(os.getpgrp() == os.getppid() or os.getpgrp() != os.getpid())")
    if sys.platform != "win32":
        assert try_on.render(tmp_path, Event()) == GarmentStatus.DONE


def test_photo_saved_twice_at_the_same_time(tmp_path, monkeypatch):
    """The second upload starts while the first one is writing its file."""
    source, target = tmp_path / "source.png", tmp_path / "person.jpg"
    Image.new("RGB", (4, 4)).save(source)
    save, nested = Image.Image.save, []

    def save_with_interruption(image, *args, **options):
        save(image, *args, **options)
        if not nested:
            nested.append(True)
            try_on.save_photo(source, target)

    monkeypatch.setattr(Image.Image, "save", save_with_interruption)
    try_on.save_photo(source, target)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["person.jpg", "source.png"]


# Stands in for FASHN: puts the top left pixel of the garment on the person, one row per call.
FAKE_FASHN = """
from types import SimpleNamespace
class TryOnPipeline:
    def __init__(self, weights_dir, device=None):
        self.row = 0
        self.device, self.inference_dtype = "cpu", "float32"
    def __call__(self, person_image, garment_image, category, garment_photo_type, num_timesteps):
        assert garment_image.mode == "RGB" and garment_photo_type == ("model" if self.row else "flat-lay")
        person_image.putpixel((0, self.row), garment_image.getpixel((0, 0)))
        self.row += 1
        return SimpleNamespace(images=[person_image])
"""


def test_renderer_script_wears_all_layers_on_one_person(tmp_path):
    """The real script in a process of its own, only with a fake model."""
    (tmp_path / "fashn_vton.py").write_text(FAKE_FASHN)
    Image.new("RGB", (4, 4), "blue").save(tmp_path / "person.jpg")
    Image.new("RGBA", (4, 4), (0, 0, 0, 0)).save(tmp_path / "cutout.png")
    Image.new("RGB", (4, 4), (255, 0, 0)).save(tmp_path / "shop.png")
    (tmp_path / "layers.json").write_text(json.dumps([
        {"path": str(tmp_path / "cutout.png"), "category": "bottoms"},  # queued by an older version
        {"path": str(tmp_path / "shop.png"), "category": "tops", "photo_type": "model"},
    ]))
    command = [sys.executable, "-m", "scripts.app.render_try_on", str(tmp_path), str(tmp_path)]
    done = subprocess.run(command, check=True, cwd=Path(__file__).parent.parent, env={**os.environ, "PYTHONPATH": str(tmp_path)},
                          capture_output=True, text=True)
    assert "Try-on on cpu with float32" in done.stdout and "tops: 0 s" in done.stdout
    with Image.open(tmp_path / "result.png") as result:
        assert result.getpixel((0, 0)) == (255, 255, 255)  # transparent became white
        assert result.getpixel((0, 1)) == (255, 0, 0)
