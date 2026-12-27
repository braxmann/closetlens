import logging
from contextlib import nullcontext
from threading import Event

from sqlalchemy import Engine, and_, or_, update
from sqlmodel import Session, select

from wardrobe.models.attribute_recognizer import AttributeRecognizer
from wardrobe.models.background_remover import BackgroundRemover
from wardrobe.models.embedder import Embedder
from wardrobe.services.garments import embed_missing, process_garment
from wardrobe.services.try_on import process_next_try_on
from wardrobe.storage.database import Garment, GarmentStatus, TryOnJob
from wardrobe.storage.files import FileStorage

logger = logging.getLogger(__name__)

POLL_SECONDS = 1


def next_pending(session: Session) -> Garment | None:
    """The oldest garment without image results, also if its attributes were already entered by hand."""
    # A failed image is not tried again until the next start, otherwise this would be an endless loop.
    edited_early = and_(
        Garment.status == GarmentStatus.DONE, Garment.cutout_path.is_(None), Garment.image_failed.is_(False),
    )
    query = (
        select(Garment)
        .where(or_(Garment.status == GarmentStatus.PENDING, edited_early))
        .order_by(Garment.created_at, Garment.id)
        .limit(1)
    )
    return session.exec(query).first()


def reset_stuck_garments(session: Session) -> None:
    """Queue interrupted jobs again, and give every garment that failed one new try."""
    session.execute(update(Garment).where(Garment.status == GarmentStatus.DONE, Garment.cutout_path.is_(None)).values(
        image_failed=False,
    ))
    session.execute(update(Garment).where(Garment.status.in_([GarmentStatus.PROCESSING, GarmentStatus.FAILED])).values(
        status=GarmentStatus.PENDING, image_failed=False,
    ))
    session.execute(update(TryOnJob).where(TryOnJob.status == GarmentStatus.PROCESSING).values(
        status=GarmentStatus.PENDING,
    ))
    session.commit()


def run_worker(
    engine: Engine,
    storage: FileStorage,
    remover: BackgroundRemover,
    recognizer: AttributeRecognizer,
    embedder: Embedder,
    stop: Event,
    free_card=nullcontext,
) -> None:
    prefer_try_on = True
    embeddings_checked = interrupted = False
    while not stop.is_set():
        try:
            # A fresh session per job: a session belongs to one thread and should not live forever.
            with Session(engine) as session:
                if interrupted:
                    # The failed job may still be marked as processing. This is the only worker, so nobody else has it.
                    reset_stuck_garments(session)
                    interrupted = False
                if not embeddings_checked:
                    embed_missing(session, embedder, stop)
                    embeddings_checked = True  # only now, so a database error leads to another try
                    continue
                if prefer_try_on and process_next_try_on(session, storage, stop, free_card):
                    prefer_try_on = False
                    continue
                garment = next_pending(session)
                if garment is not None:
                    process_garment(session, storage, garment, remover, recognizer, embedder)
                    prefer_try_on = True
                    continue
                if not prefer_try_on and process_next_try_on(session, storage, stop, free_card):
                    continue
        except Exception:
            # For example a locked database. Without this the thread would end and every later upload would wait forever.
            logger.exception("Worker error, trying again")
            interrupted = True
        stop.wait(POLL_SECONDS)  # nothing to do; wakes up early when stop is set
