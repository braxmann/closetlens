from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from threading import Event

import numpy as np
import pytest
from PIL import Image
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from tests.conftest import FakeEmbedder, photo_bytes
from wardrobe.jobs.worker import next_pending, reset_stuck_garments, run_worker
from wardrobe.models.attributes import GarmentAttributes
from wardrobe.services import try_on
from wardrobe.services.garments import (
    correct_garment, create_garment, embed_missing, process_garment, search_garments, similar_garments,
)
from wardrobe.storage.database import Garment, GarmentStatus, TryOnJob


class FakeBackgroundRemover:
    def rem_background(self, image):
        return image.convert("RGBA")


class FailingBackgroundRemover:
    def rem_background(self, image):
        raise RuntimeError("model failed")


class FakeRecognizer:
    def recognize_attributes(self, image):
        return GarmentAttributes(category="pants", main_color="blue", pattern="solid")


class CorrectingRecognizer:
    def __init__(self, session, garment):
        self.session = session
        self.garment = garment

    def recognize_attributes(self, image):
        correction = GarmentAttributes(category="dress", main_color="red", pattern="dotted")
        correct_garment(self.session, self.garment, correction)
        return GarmentAttributes(category="pants", main_color="blue", pattern="solid")


def test_create_garment_is_pending(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    assert garment.status == GarmentStatus.PENDING
    assert Path(garment.photo_path).exists()
    

def test_process_garment_saves_attributes(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    process_garment(session, storage, garment, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.status == GarmentStatus.DONE
    assert garment.category == "pants"
    assert Path(garment.cutout_path).exists()
    assert (storage.base_dir / "thumbnails" / Path(garment.cutout_path).name).exists()


def test_process_garment_saves_embedding(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    process_garment(session, storage, garment, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    session.refresh(garment)  # read back what is really in the database
    assert garment.embedding_model == "fake-embedder"
    assert np.frombuffer(garment.embedding, dtype=np.float32).tolist() == pytest.approx([0.6, 0.8])


def test_process_garment_marks_failure(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    process_garment(session, storage, garment, FailingBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.status == GarmentStatus.FAILED

def test_process_garment_keeps_correction(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    recognizer = CorrectingRecognizer(session, garment)
    process_garment(session, storage, garment, FakeBackgroundRemover(), recognizer, FakeEmbedder())
    assert garment.category == "dress"
    assert Path(garment.cutout_path).exists()
    # The correction only concerns the attributes; the image embedding is stored anyway.
    assert garment.embedding is not None


def add_embedded(session, vector, model="fake-embedder") -> Garment:
    garment = Garment(
        photo_path="x.jpeg", status=GarmentStatus.DONE, embedding_model=model,
        embedding=np.array(vector, dtype=np.float32).tobytes(),
    )
    session.add(garment)
    session.commit()
    session.refresh(garment)
    return garment


def test_similar_garments_most_similar_first_without_itself(session):
    shirt = add_embedded(session, [1.0, 0.0])
    close = add_embedded(session, [0.8, 0.6])
    far = add_embedded(session, [0.0, 1.0])
    add_embedded(session, [1.0, 0.0], model="other-model")  # other vector space, never compared
    assert [g.id for g in similar_garments(session, shirt, k=5)] == [close.id, far.id]


def test_similar_garments_without_embedding_is_empty(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    assert similar_garments(session, garment) == []


def test_search_garments_finds_the_matching_image(session):
    # FakeEmbedder embeds every text as [1, 0].
    match = add_embedded(session, [1.0, 0.0])
    add_embedded(session, [0.0, 1.0])
    assert search_garments(session, FakeEmbedder(), "blue linen shirt", k=1) == [match]


def test_search_without_any_embeddings_is_empty(session):
    assert search_garments(session, FakeEmbedder(), "anything") == []


def test_worker_failure_after_manual_edit_keeps_done(session, storage):
    garment = create_garment(session, storage, photo_bytes())

    class EditThenFail:
        def recognize_attributes(self, image):
            with Session(session.get_bind()) as editor:
                correction = GarmentAttributes(category="dress", main_color="red", pattern="dotted")
                correct_garment(editor, editor.get(Garment, garment.id), correction)
            raise RuntimeError("model failed after correction")

    process_garment(session, storage, garment, FakeBackgroundRemover(), EditThenFail(), FakeEmbedder())
    assert garment.status == GarmentStatus.DONE
    assert garment.category == "dress"


def test_job_selected_before_manual_edit_cannot_overwrite_it(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    with Session(session.get_bind()) as editor:
        correction = GarmentAttributes(category="dress", main_color="red", pattern="dotted")
        correct_garment(editor, editor.get(Garment, garment.id), correction)

    process_garment(session, storage, garment, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.category == "dress"
    assert garment.status == GarmentStatus.DONE


def test_try_on_queue_finishes_with_stub_renderer(session, storage, monkeypatch):
    garment = create_garment(session, storage, photo_bytes())
    cutout = storage.save_cutout(Image.new("RGBA", (4, 4), "red"))
    garment.cutout_path = str(cutout)
    garment.category = "shirt"
    session.commit()
    job = try_on.queue_try_on(session, storage, [garment], BytesIO(photo_bytes()))
    calls = []

    def stub_render(folder, stop):
        calls.append(folder)
        Image.new("RGB", (4, 4)).save(folder / "result.png")
        return GarmentStatus.DONE
    monkeypatch.setattr(try_on, "render", stub_render)
    assert try_on.process_next_try_on(session, storage, Event())
    assert session.get(TryOnJob, job.id).status == GarmentStatus.DONE
    # The photos of the person are gone, only the result stays.
    assert [path.name for path in sorted(calls[0].iterdir())] == ["layers.json", "result.png"]
    assert not try_on.process_next_try_on(session, storage, Event())
    assert len(calls) == 1


def test_worker_frees_the_card_only_while_a_try_on_renders(session, storage, monkeypatch):
    session.add(TryOnJob(id="job"))
    session.commit()
    (storage.base_dir / "try_on" / "job").mkdir(parents=True)
    stop, events = Event(), []

    @contextmanager
    def free_card():
        events.append("free")
        yield
        events.append("back")

    def stub_render(folder, stop):
        events.append("render")
        return GarmentStatus.DONE

    monkeypatch.setattr(try_on, "render", stub_render)
    monkeypatch.setattr(stop, "wait", lambda seconds: stop.set())  # the queue is empty
    run_worker(session.get_bind(), storage, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder(), stop, free_card)
    assert events == ["free", "render", "back"]


def test_garment_edited_before_processing_still_gets_image_results(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    correct_garment(session, garment, GarmentAttributes(category="dress", main_color="red", pattern="dotted"))
    assert next_pending(session) == garment

    process_garment(session, storage, garment, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.category == "dress"
    assert garment.status == GarmentStatus.DONE
    assert Path(garment.cutout_path).exists()
    assert garment.embedding is not None
    assert next_pending(session) is None


def test_worker_tries_a_broken_edited_garment_only_once(session, storage, monkeypatch):
    garment = create_garment(session, storage, photo_bytes())
    correct_garment(session, garment, GarmentAttributes(category="dress", main_color="red", pattern="dotted"))
    stop = Event()
    attempts = []

    class CountingRemover:
        def rem_background(self, image):
            attempts.append(1)
            if len(attempts) > 1:
                stop.set()
            raise RuntimeError("model failed")

    # The worker only waits when it finds no more work.
    monkeypatch.setattr(stop, "wait", lambda seconds: stop.set())
    run_worker(session.get_bind(), storage, CountingRemover(), FakeRecognizer(), FakeEmbedder(), stop)
    session.refresh(garment)
    assert len(attempts) == 1
    assert garment.status == GarmentStatus.DONE
    assert garment.category == "dress"


def test_embed_missing_fills_old_garments_and_skips_broken_files(session, storage):
    cutout = str(storage.save_cutout(Image.new("RGBA", (4, 4), "red")))
    old = Garment(photo_path="x", cutout_path=cutout, category="shirt", status=GarmentStatus.DONE)
    other_model = Garment(photo_path="x", cutout_path=cutout, status=GarmentStatus.DONE, embedding=b"", embedding_model="old")
    broken = Garment(photo_path="x", cutout_path="missing.png", status=GarmentStatus.DONE)
    waiting = Garment(photo_path="x")
    session.add_all([broken, old, other_model, waiting])
    session.commit()

    assert embed_missing(session, FakeEmbedder()) == 2
    assert old.category == "shirt"
    assert {g.id for g in search_garments(session, FakeEmbedder(), "anything")} == {old.id, other_model.id}
    assert broken.embedding is None and waiting.embedding is None
    assert embed_missing(session, FakeEmbedder()) == 0


def test_embed_missing_ends_early_when_the_server_stops(session, storage):
    cutout = str(storage.save_cutout(Image.new("RGBA", (4, 4), "red")))
    session.add_all([Garment(photo_path="x", cutout_path=cutout, status=GarmentStatus.DONE) for _ in range(3)])
    session.commit()
    stop = Event()

    class StoppingEmbedder(FakeEmbedder):
        def embed_images(self, images):
            stop.set()
            return super().embed_images(images)

    assert embed_missing(session, StoppingEmbedder(), stop) == 1


def test_failed_image_is_tried_again_after_a_restart(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    correct_garment(session, garment, GarmentAttributes(category="dress", main_color="red", pattern="dotted"))
    process_garment(session, storage, garment, FailingBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.image_failed
    assert next_pending(session) is None
    reset_stuck_garments(session)
    assert next_pending(session) == garment
    process_garment(session, storage, garment, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.cutout_path and not garment.image_failed


def test_garment_without_attributes_is_tried_again_after_a_restart(session, storage):
    garment = create_garment(session, storage, photo_bytes())
    process_garment(session, storage, garment, FailingBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.status == GarmentStatus.FAILED
    assert next_pending(session) is None
    reset_stuck_garments(session)
    process_garment(session, storage, next_pending(session), FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder())
    assert garment.status == GarmentStatus.DONE and not garment.image_failed


def test_worker_survives_a_database_error(session, storage, monkeypatch):
    from wardrobe.jobs import worker
    garment = create_garment(session, storage, photo_bytes())
    stop = Event()
    monkeypatch.setattr(worker, "POLL_SECONDS", 0)
    calls = []

    def fail_once(session, storage, garment, *models):
        calls.append(1)
        if len(calls) == 1:
            # The job was already claimed when the database failed.
            garment.status = GarmentStatus.PROCESSING
            session.commit()
            raise OperationalError("UPDATE garment", {}, Exception("database is locked"))
        process_garment(session, storage, garment, *models)
        stop.set()

    monkeypatch.setattr(worker, "process_garment", fail_once)
    run_worker(session.get_bind(), storage, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder(), stop)
    session.refresh(garment)
    assert garment.status == GarmentStatus.DONE


def test_worker_repeats_the_embedding_check_after_a_database_error(session, storage, monkeypatch):
    from wardrobe.jobs import worker
    stop = Event()
    monkeypatch.setattr(worker, "POLL_SECONDS", 0)
    calls = []

    def fail_once(session, embedder, stop):
        calls.append(1)
        if len(calls) == 1:
            raise OperationalError("SELECT garment", {}, Exception("database is locked"))

    monkeypatch.setattr(worker, "embed_missing", fail_once)
    # The worker reaches the queue only after a successful check.
    monkeypatch.setattr(worker, "process_next_try_on", lambda *args: stop.set())
    run_worker(session.get_bind(), storage, FakeBackgroundRemover(), FakeRecognizer(), FakeEmbedder(), stop)
    assert len(calls) == 2
