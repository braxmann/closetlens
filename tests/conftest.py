"""Fixtures and helpers for all tests. No test loads a real model or touches data/."""
from io import BytesIO

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlmodel import Session

from wardrobe.api.dependencies import get_embedder, get_session, get_storage
from wardrobe.api.main import app
from wardrobe.storage.database import create_db
from wardrobe.storage.files import FileStorage


def photo_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, format="JPEG")
    return buffer.getvalue()


class FakeEmbedder:
    name = "fake-embedder"

    def embed_images(self, images):
        return np.array([[0.6, 0.8] for _ in images])

    def embed_texts(self, texts):
        return np.array([[1.0, 0.0] for _ in texts])


@pytest.fixture
def engine(tmp_path):
    return create_db(tmp_path / "test.db")


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session


@pytest.fixture
def storage(tmp_path):
    return FileStorage(tmp_path)


@pytest.fixture
def client(engine, storage):
    """The app with a temporary database and folder. client.engine gives a test direct access to the database."""
    def temporary_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = temporary_session
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_embedder] = lambda: FakeEmbedder()
    # Without "with TestClient(...)" the lifespan does not run, so no worker and no real models.
    client = TestClient(app)
    client.engine = engine
    yield client
    app.dependency_overrides.clear()
