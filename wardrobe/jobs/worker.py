from threading import Event

from sqlalchemy import Engine, update
from sqlmodel import Session, select

from wardrobe.models.attribute_recognizer import AttributeRecognizer
from wardrobe.models.background_remover import BackgroundRemover
from wardrobe.models.embedder import Embedder
from wardrobe.services.garments import process_garment
from wardrobe.services.try_on import process_next_try_on
from wardrobe.storage.database import Garment, GarmentStatus, TryOnJob
from wardrobe.storage.files import FileStorage

POLL_SECONDS = 1


def next_pending(session: Session) -> Garment | None:
    query = (
        select(Garment)
        .where(Garment.status == GarmentStatus.PENDING)
        .order_by(Garment.created_at, Garment.id)
        .limit(1)
    )
    return session.exec(query).first()


def reset_stuck_garments(session: Session) -> None:
    session.execute(update(Garment).where(Garment.status == GarmentStatus.PROCESSING).values(
        status=GarmentStatus.PENDING,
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
) -> None:
    prefer_try_on = True
    while not stop.is_set():
        # A fresh session per job: a session belongs to one thread and should not live forever.
        with Session(engine) as session:
            if prefer_try_on and process_next_try_on(session, storage):
                prefer_try_on = False
                continue
            garment = next_pending(session)
            if garment is not None:
                process_garment(session, storage, garment, remover, recognizer, embedder)
                prefer_try_on = True
                continue
            if not prefer_try_on and process_next_try_on(session, storage):
                continue
        stop.wait(POLL_SECONDS)  # nothing to do; wakes up early when stop is set
