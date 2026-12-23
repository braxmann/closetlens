import sqlite3

from sqlmodel import Session

from wardrobe.storage.database import Garment, GarmentStatus, create_db


def test_pre_embedding_database_survives_two_startups(tmp_path):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as connection:
        connection.execute("""
            CREATE TABLE garment (
                id INTEGER PRIMARY KEY, photo_path VARCHAR NOT NULL, created_at DATETIME NOT NULL,
                status VARCHAR NOT NULL, cutout_path VARCHAR, category VARCHAR, main_color VARCHAR,
                pattern VARCHAR, brand VARCHAR, material VARCHAR, formality VARCHAR
            )
        """)
        connection.execute("""
            INSERT INTO garment (id, photo_path, created_at, status, brand)
            VALUES (1, 'old.jpeg', '2026-10-01', 'DONE', 'Handmade')
        """)
    for _ in range(2):
        engine = create_db(path)
        with Session(engine) as session:
            garment = session.get(Garment, 1)
            assert garment.brand == "Handmade"
            assert garment.status == GarmentStatus.DONE
            assert garment.embedding is None
            assert garment.embedding_model is None
            assert garment.image_failed is False
        engine.dispose()
