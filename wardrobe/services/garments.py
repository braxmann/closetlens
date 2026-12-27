import logging
from io import BytesIO

import numpy as np
from PIL import Image
from sqlalchemy import update
from sqlmodel import select

from wardrobe.images import open_upright
from wardrobe.storage.database import Garment, GarmentStatus

logger = logging.getLogger(__name__)


def finished_garments(session) -> list[Garment]:
    return session.exec(select(Garment).where(Garment.status == GarmentStatus.DONE).order_by(Garment.id)).all()


def create_garment(session, storage, data: bytes) -> Garment:
    """Save a photo and queue it for the worker. Raises UnreadableImage."""
    open_upright(BytesIO(data))  # better to say it now than to show "Fehler" minutes later
    path = storage.save_photo(data)
    garment = Garment(photo_path=str(path))
    session.add(garment)
    session.commit()
    session.refresh(garment)
    return garment


def process_garment(session, storage, garment, remover, recognizer, embedder) -> None:
    garment_id = garment.id
    row = update(Garment).where(Garment.id == garment_id)
    claim = session.execute(
        row.where(Garment.status == GarmentStatus.PENDING).values(status=GarmentStatus.PROCESSING)
    )
    session.commit()
    # Edited by hand before its turn: the attributes are final, but the image results are still missing.
    edited = claim.rowcount == 0
    if edited:
        session.refresh(garment)
        if garment.status != GarmentStatus.DONE or garment.cutout_path is not None:
            return

    processing = row.where(Garment.status == GarmentStatus.PROCESSING)
    try:
        with Image.open(garment.photo_path) as image:
            cutout = remover.rem_background(image)
            attributes = None if edited else recognizer.recognize_attributes(cutout)
            embedding = embedder.embed_images([cutout])[0]
            path = storage.save_cutout(cutout)

        # A manual edit can finish while the models run. Keep the image results in either case.
        session.execute(row.values(
            embedding=embedding.astype(np.float32).tobytes(),
            embedding_model=embedder.name,
            cutout_path=str(path),
            image_failed=False,
        ))
        if attributes is not None:
            session.execute(processing.values(**attributes.model_dump(), status=GarmentStatus.DONE))
        session.commit()
    except Exception:
        logger.exception("Processing failed for garment %s", garment_id)
        session.rollback()
        session.execute(row.values(image_failed=True))
        session.execute(processing.values(status=GarmentStatus.FAILED))
        session.commit()


def embed_missing(session, embedder, stop=None) -> int:
    """Embed finished cutouts that have no vector from this model yet, and return how many were added.

    Such garments come from before M5 or from an earlier embedding model. Search never finds them otherwise.
    A set stop event ends the work early; the next start continues with the rest.
    """
    rows = session.exec(
        select(Garment.id, Garment.cutout_path)
        .where(Garment.cutout_path.is_not(None), Garment.embedding_model.is_distinct_from(embedder.name))
        .order_by(Garment.id)
    ).all()
    added = 0
    for garment_id, cutout_path in rows:
        if stop is not None and stop.is_set():
            break
        try:
            with Image.open(cutout_path) as cutout:
                embedding = embedder.embed_images([cutout])[0]
        except Exception:
            # One unreadable file must not keep the others out of the search.
            logger.exception("Embedding failed for garment %s", garment_id)
            continue
        # Only these two columns: a manual edit may be saved at the same time.
        session.execute(update(Garment).where(Garment.id == garment_id).values(
            embedding=embedding.astype(np.float32).tobytes(), embedding_model=embedder.name,
        ))
        session.commit()
        added += 1
    return added


def correct_garment(session, garment, correction) -> Garment:
    session.execute(update(Garment).where(Garment.id == garment.id).values(
        **correction.model_dump(), status=GarmentStatus.DONE,
    ))
    session.commit()
    session.refresh(garment)
    return garment


def load_embeddings(session, model: str) -> tuple[list[Garment], np.ndarray]:
    """All garments with an embedding from this model, and their vectors as a matrix with one row per garment.

    Row i of the matrix belongs to garments[i].
    """
    # Vectors of different models live in different spaces and must never be compared.
    query = select(Garment).where(Garment.embedding_model == model)
    garments = list(session.exec(query).all())
    if not garments:  # nothing embedded yet
        vectors = np.empty((0, 768), dtype=np.float32)
    else:
        vectors = np.stack([np.frombuffer(garment.embedding, dtype=np.float32) for garment in garments])
    return garments, vectors


def best_matches(garments: list[Garment], vectors: np.ndarray, query: np.ndarray, k: int | None) -> list[Garment]:
    """The k garments whose vectors have the highest cosine similarity to query, most similar first.

    All vectors are normalized, so the dot product is the cosine similarity.
    """
    if not garments:  # the empty matrix has no known width, so there is nothing to multiply
        return []
    similarities = vectors @ query
    order = np.argsort(similarities)[::-1]  # argsort sorts ascending; reversed = most similar first
    return [garments[i] for i in order[:k]]


def similar_garments(session, garment: Garment, k: int = 6) -> list[Garment]:
    """The k garments whose image is most similar to this one, most similar first."""
    if garment.embedding is None:  # not processed yet
        return []
    garments, vectors = load_embeddings(session, garment.embedding_model)
    query = np.frombuffer(garment.embedding, dtype=np.float32)
    # The garment itself is always the most similar one, so ask for one more and drop it.
    matches = best_matches(garments, vectors, query, k + 1)
    return [match for match in matches if match.id != garment.id][:k]


def search_garments(session, embedder, text: str, k: int | None = 6) -> list[Garment]:
    """The k garments whose image fits a text like "blue linen shirt" best, most similar first; k=None: all."""
    garments, vectors = load_embeddings(session, embedder.name)
    query = embedder.embed_texts([text])[0]
    return best_matches(garments, vectors, query, k)
