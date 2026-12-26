"""Add missing image embeddings to the wardrobe, for example on a Mac where the worker is off.

The server's worker does the same at startup. Loads one Marqo model and embeds one image at a time.
Run from the project root: .venv/bin/python -m scripts.embed_garments
"""
from sqlmodel import Session

from wardrobe.models.embedder import OpenClipEmbedder
from wardrobe.services.garments import embed_missing
from wardrobe.storage.database import create_db

MODEL = "hf-hub:Marqo/marqo-fashionSigLIP"


def main() -> None:
    with Session(create_db()) as session:
        print(f"Embedded {embed_missing(session, OpenClipEmbedder(MODEL))} garments")


if __name__ == "__main__":
    main()
