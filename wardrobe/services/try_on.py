"""Local try-on jobs. One worker serializes inference with garment processing."""
import json
import logging
import os
import shutil
import subprocess
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from time import monotonic
from typing import BinaryIO, Literal
from uuid import uuid4

from sqlalchemy import update
from sqlmodel import select

from wardrobe.images import on_white, open_upright
from wardrobe.storage.database import GarmentStatus, TryOnJob

logger = logging.getLogger(__name__)
CATEGORIES = {
    "pants": "bottoms", "shorts": "bottoms", "skirt": "bottoms", "dress": "one-pieces",
    "shirt": "tops", "t-shirt": "tops", "sweater": "tops", "jacket": "tops",
}
PYTHON = Path("data/m9/venv") / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
WEIGHTS = Path("data/m9/weights")
EXAMPLE = Path("data/m9/fashn/examples/data/model.webp")
MAX_RENDER_SECONDS = 30 * 60
INPUT_PHOTOS = ("person.jpg", "garment.jpg")

Region = Literal["tops", "bottoms", "one-pieces"]
# FASHN wants to know what a garment photo shows: the garment alone, or someone wearing it.
PhotoType = Literal["flat-lay", "model"]


class NothingToWear(ValueError):
    """None of the garments can be shown, or a cut-out picture is missing."""


@dataclass
class ShopPhoto:
    """A garment the user does not own, for example a picture from an online shop."""
    image: BinaryIO
    region: Region
    photo_type: PhotoType


def is_installed() -> bool:
    return PYTHON.is_file() and (WEIGHTS / "model.safetensors").is_file()


def save_photo(photo: BinaryIO | Path, target: Path) -> None:
    """Save as JPEG. Raises UnreadableImage before anything is written, so a bad upload never replaces a good photo."""
    image = on_white(open_upright(photo))
    target.parent.mkdir(parents=True, exist_ok=True)
    # A name of its own, because a double click on "Speichern" saves twice at the same time.
    temporary = target.with_name(f"{uuid4().hex}.tmp")
    try:
        image.save(temporary, format="JPEG", quality=95)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def layers_for(garments):
    """The garments FASHN can show together. It has no category for shoes.

    Each pass replaces the clothes in its region, so a jacket would erase the top or dress under it.
    """
    layers = [g for g in garments if g.category in CATEGORIES]
    inner = [g for g in layers if g.category != "jacket"]
    return inner if any(CATEGORIES[g.category] != "bottoms" for g in inner) else layers


def render(folder: Path, stop: Event) -> GarmentStatus:
    """Run the renderer. PENDING means the server is stopping and the job should run again later."""
    # Its own process group: Ctrl+C in the server's terminal must not hit the renderer directly, because its exit
    # would look like a failed job. The finally block below ends it instead.
    group = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True})
    process = subprocess.Popen([str(PYTHON), "-m", "scripts.app.render_try_on", str(folder), str(WEIGHTS)], **group)
    deadline = monotonic() + MAX_RENDER_SECONDS
    try:
        while process.poll() is None:
            if stop.wait(0.5):
                return GarmentStatus.PENDING
            if monotonic() > deadline:
                logger.error("Try-on in %s stopped after %s seconds", folder, MAX_RENDER_SECONDS)
                return GarmentStatus.FAILED
        if process.returncode:
            logger.error("Try-on in %s failed with exit code %s", folder, process.returncode)
            return GarmentStatus.FAILED
        return GarmentStatus.DONE
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def queue_try_on(session, storage, garments, portrait, shop: ShopPhoto | None = None) -> TryOnJob:
    """Queue an outfit: garments from the wardrobe, a garment from a shop photo, or both together."""
    layers = layers_for(garments)
    if shop:
        # The shop garment takes the place of an own one: a new top replaces the top, a dress replaces everything.
        layers = [g for g in layers if {CATEGORIES[g.category], shop.region} == {"tops", "bottoms"}]
    if not layers and not shop:
        raise NothingToWear("No garment can be shown")
    if any(not g.cutout_path or not Path(g.cutout_path).is_file() for g in layers):
        raise NothingToWear("A garment has no cut-out picture yet")
    job = TryOnJob(id=uuid4().hex)
    folder = storage.base_dir / "try_on" / job.id
    folder.mkdir(parents=True)
    try:
        save_photo(portrait, folder / "person.jpg")
        pieces = [
            {"path": str(Path(g.cutout_path).resolve()), "category": CATEGORIES[g.category], "photo_type": "flat-lay"}
            for g in layers
        ]
        if shop:
            picture = folder / "garment.jpg"
            save_photo(shop.image, picture)
            pieces.append({"path": str(picture.resolve()), "category": shop.region, "photo_type": shop.photo_type})
        (folder / "layers.json").write_text(json.dumps(pieces))
        session.add(job)
        session.commit()
    except Exception:
        shutil.rmtree(folder)
        raise
    return job


def process_next_try_on(session, storage, stop: Event, free_card=nullcontext):
    """free_card makes room on the graphics card for as long as the renderer runs."""
    job_id = session.exec(select(TryOnJob.id).where(TryOnJob.status == GarmentStatus.PENDING)
                          .order_by(TryOnJob.created_at).limit(1)).first()
    if job_id is None:
        return False
    row = update(TryOnJob).where(TryOnJob.id == job_id)
    claim = session.execute(row.where(TryOnJob.status == GarmentStatus.PENDING).values(status=GarmentStatus.PROCESSING))
    session.commit()
    if claim.rowcount:
        folder = storage.base_dir / "try_on" / job_id
        try:
            with free_card():
                status = render(folder, stop)
        except OSError:
            logger.exception("Try-on job %s failed", job_id)
            status = GarmentStatus.FAILED
        session.execute(row.values(status=status))
        session.commit()
        if status != GarmentStatus.PENDING:
            # Not needed any more. Otherwise "Foto löschen" would leave a copy in every job.
            for photo in INPUT_PHOTOS:
                (folder / photo).unlink(missing_ok=True)
    return True


def recent_try_ons(session, count: int) -> list[TryOnJob]:
    return session.exec(select(TryOnJob).order_by(TryOnJob.created_at.desc()).limit(count)).all()


def delete_try_on(session, storage, job: TryOnJob) -> None:
    shutil.rmtree(storage.base_dir / "try_on" / job.id, ignore_errors=True)
    session.delete(job)
    session.commit()
