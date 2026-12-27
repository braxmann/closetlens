from fastapi.testclient import TestClient
from sqlmodel import Session

from tests.conftest import photo_bytes
from wardrobe.api.main import app
from wardrobe.storage.database import Garment, create_db

CORRECTION = {"category": "pants", "main_color": "blue", "pattern": "solid"}


def upload(client) -> dict:
    response = client.post("/garments", files={"photo": ("photo.jpeg", photo_bytes(), "image/jpeg")})
    assert response.status_code == 200
    return response.json()


def test_upload_is_pending_and_listed(client):
    garment = upload(client)
    assert garment["status"] == "pending"
    assert [g["id"] for g in client.get("/garments").json()] == [garment["id"]]


def test_upload_without_photo_is_rejected(client):
    assert client.post("/garments").status_code == 422


def test_get_unknown_garment_is_404(client):
    assert client.get("/garments/999").status_code == 404


def test_correction_sets_attributes_and_done(client):
    garment = upload(client)
    response = client.patch(f"/garments/{garment['id']}", json=CORRECTION)
    assert response.status_code == 200
    assert response.json()["category"] == "pants"
    assert response.json()["status"] == "done"


def test_correction_with_invalid_value_is_rejected(client):
    garment = upload(client)
    response = client.patch(f"/garments/{garment['id']}", json={**CORRECTION, "category": "Hose"})
    assert response.status_code == 422


def test_garment_with_embedding_is_listed_without_the_bytes(client):
    garment = upload(client)
    with Session(client.engine) as session:
        stored = session.get(Garment, garment["id"])
        stored.embedding = bytes([0, 200, 255, 1])  # not valid UTF-8, like a real float32 vector
        stored.embedding_model = "fake-embedder"
        session.commit()

    response = client.get("/garments")
    assert response.status_code == 200
    assert "embedding" not in response.json()[0]
    assert response.json()[0]["embedding_model"] == "fake-embedder"


def test_model_free_startup(tmp_path, monkeypatch):
    from wardrobe.api import main
    monkeypatch.setenv("CLOSETLENS_MODELS", "0")
    monkeypatch.setattr(main, "get_engine", lambda: create_db(tmp_path / "test.db"))
    with TestClient(app):
        assert app.state.embedder is None
