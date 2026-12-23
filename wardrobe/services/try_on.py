"""Local try-on jobs. One worker serializes inference with garment processing."""
import json
import logging
import os
import subprocess
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps
from sqlalchemy import update
from sqlmodel import select

from wardrobe.storage.database import GarmentStatus, TryOnJob

logger = logging.getLogger(__name__)
CATEGORIES = {
    "pants": "bottoms", "shorts": "bottoms", "skirt": "bottoms", "dress": "one-pieces",
    "shirt": "tops", "t-shirt": "tops", "sweater": "tops", "jacket": "tops",
}
PYTHON = Path("data/m9/venv") / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
WEIGHTS = Path("data/m9/weights")
EXAMPLE = Path("data/m9/fashn/examples/data/model.webp")


def queue_try_on(session, storage, garments, portrait):
    # Shoes are outside the three categories supported by FASHN.
    layers = [g for g in garments if g.category in CATEGORIES]
    if not layers or any(not g.cutout_path or not Path(g.cutout_path).is_file() for g in layers):
        raise ValueError("Für die Anprobe fehlen freigestellte Teile.")
    job = TryOnJob(id=uuid4().hex)
    folder = storage.base_dir / "try_on" / job.id
    folder.mkdir(parents=True)
    try:
        with Image.open(portrait) as image:
            ImageOps.exif_transpose(image).convert("RGB").save(folder / "person.jpg", quality=95)
        pieces = [{"path": str(Path(g.cutout_path).resolve()), "category": CATEGORIES[g.category]} for g in layers]
        (folder / "layers.json").write_text(json.dumps(pieces))
        session.add(job)
        session.commit()
    except Exception:
        import shutil
        shutil.rmtree(folder)
        raise
    return job


def process_next_try_on(session, storage):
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
            subprocess.run([str(PYTHON), "-m", "scripts.render_try_on", str(folder), str(WEIGHTS)], check=True)
            status = GarmentStatus.DONE
        except (OSError, subprocess.SubprocessError):
            logger.exception("Try-on job %s failed", job_id)
            status = GarmentStatus.FAILED
        session.execute(row.values(status=status))
        session.commit()
    return True
