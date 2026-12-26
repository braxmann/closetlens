import subprocess
import sys
from threading import Event, Timer
from time import monotonic

import pytest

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
