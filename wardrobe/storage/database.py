from datetime import date, datetime, timezone
from enum import Enum
from pathlib import Path

from sqlalchemy import Engine, inspect
from sqlmodel import Field, SQLModel, create_engine

DATABASE_PATH = Path("data/wardrobe.db")


class GarmentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class Garment(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    photo_path: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: GarmentStatus = Field(default=GarmentStatus.PENDING, index=True)

    # Empty until the worker has processed the photo.
    cutout_path: str | None = None

    # One column per attribute, so the gallery can filter on them. Values are validated by GarmentAttributes.
    category: str | None = Field(default=None, index=True)
    main_color: str | None = Field(default=None, index=True)
    pattern: str | None = None
    brand: str | None = None
    material: str | None = None
    formality: str | None = None

    # Image embedding of the cutout as float32 bytes (np.frombuffer(..., dtype=np.float32)), set by the worker.
    # exclude=True: raw bytes cannot be written as JSON, and API clients have no use for them.
    embedding: bytes | None = Field(default=None, exclude=True)
    embedding_model: str | None = None
    # The last try to cut out the photo failed. Separate from status, which a manual edit sets to DONE.
    image_failed: bool = False


class TryOnJob(SQLModel, table=True):
    id: str = Field(primary_key=True)
    status: GarmentStatus = Field(default=GarmentStatus.PENDING, index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Wear(SQLModel, table=True):
    garment_id: int = Field(foreign_key="garment.id", primary_key=True)
    day: date = Field(primary_key=True)


def create_db(path: Path = DATABASE_PATH) -> Engine:
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{path}")
    with engine.begin() as connection:
        # Serialize first-time setup when two processes open the same SQLite file.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        SQLModel.metadata.create_all(connection)
        columns = {column["name"] for column in inspect(connection).get_columns("garment")}
        # create_all only creates missing tables. Garments from before M5 have no embeddings.
        if "embedding" not in columns:
            connection.exec_driver_sql("ALTER TABLE garment ADD COLUMN embedding BLOB")
        if "embedding_model" not in columns:
            connection.exec_driver_sql("ALTER TABLE garment ADD COLUMN embedding_model VARCHAR")
        if "image_failed" not in columns:
            connection.exec_driver_sql("ALTER TABLE garment ADD COLUMN image_failed BOOLEAN NOT NULL DEFAULT 0")
    return engine
