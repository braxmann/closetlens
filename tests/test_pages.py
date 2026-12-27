import json
from io import BytesIO

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlmodel import Session, select

from wardrobe.api.dependencies import get_embedder
from wardrobe.api.main import app, get_session, get_storage
from wardrobe.storage.database import Garment, create_db
from wardrobe.storage.files import FileStorage


def photo_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, format="JPEG")
    return buffer.getvalue()


class FakeEmbedder:
    name = "fake-embedder"

    def embed_texts(self, texts):
        return np.array([[1.0, 0.0] for _ in texts])


def set_embedding(client, garment_id: int, vector: list[float]) -> None:
    """Stores an embedding directly, as the worker would."""
    with Session(client.engine) as session:
        garment = session.get(Garment, garment_id)
        garment.embedding = np.array(vector, dtype=np.float32).tobytes()
        garment.embedding_model = "fake-embedder"
        session.add(garment)
        session.commit()


@pytest.fixture
def client(tmp_path):
    engine = create_db(tmp_path / "test.db")

    def test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    app.dependency_overrides[get_storage] = lambda: FileStorage(tmp_path)
    app.dependency_overrides[get_embedder] = lambda: FakeEmbedder()
    # Without "with TestClient(...)" the lifespan does not run, so no worker and no real models.
    client = TestClient(app)
    client.engine = engine
    yield client
    app.dependency_overrides.clear()


def upload(client) -> str:
    response = client.post("/upload", files={"photo": ("photo.jpeg", photo_bytes(), "image/jpeg")})
    assert response.status_code == 200
    return response.text


def test_empty_gallery(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "0 Teile" in response.text


def test_upload_returns_polling_icon_and_count(client):
    html = upload(client)
    assert 'id="garment-1"' in html
    assert 'hx-trigger="every 2s"' in html  # still pending, so it keeps asking
    assert "1 Teil<" in html


def test_edit_saves_correction_and_polls_until_the_image_is_there(client):
    upload(client)
    form = {"category": "pants", "main_color": "blue", "pattern": "solid", "brand": "null", "material": ""}
    response = client.post("/items/1", data=form, follow_redirects=False)
    assert response.status_code == 303

    icon = client.get("/items/1/icon").text
    assert "Hose" in icon
    assert "hx-trigger" in icon  # the worker still adds the image

    with Session(client.engine) as session:
        session.get(Garment, 1).cutout_path = "a.png"
        session.commit()
    assert "hx-trigger" not in client.get("/items/1/icon").text


def test_edit_rejects_invalid_value(client):
    upload(client)
    form = {"category": "Hose", "main_color": "blue", "pattern": "solid"}
    assert client.post("/items/1", data=form).status_code == 422


def test_filter_by_category(client):
    upload(client)
    upload(client)
    client.post("/items/1", data={"category": "pants", "main_color": "blue", "pattern": "solid"})
    html = client.get("/", params={"category": "pants"}).text
    assert 'id="garment-1"' in html
    assert 'id="garment-2"' not in html


def test_unknown_item_is_404(client):
    assert client.get("/items/999").status_code == 404


def test_search_ranks_best_match_first(client):
    for _ in range(3):
        upload(client)
    set_embedding(client, 1, [0.0, 1.0])
    set_embedding(client, 2, [1.0, 0.0])  # FakeEmbedder embeds every text as [1, 0]
    # garment 3 has no embedding yet and cannot be found
    html = client.get("/", params={"q": "red shirt"}).text
    assert html.index('id="garment-2"') < html.index('id="garment-1"')
    assert 'id="garment-3"' not in html


def test_detail_shows_similar_garments(client):
    upload(client)
    upload(client)
    set_embedding(client, 1, [1.0, 0.0])
    set_embedding(client, 2, [0.8, 0.6])
    html = client.get("/items/1").text
    assert "Ähnliche Teile" in html
    assert 'id="garment-2"' in html


def test_outfits_and_daily_wear(client):
    from wardrobe.storage.database import GarmentStatus
    with Session(client.engine) as session:
        for i, category in enumerate(("shirt", "pants", "t-shirt", "sweater"), 1):
            session.add(Garment(id=i, category=category, photo_path="sample", status=GarmentStatus.DONE))
        session.commit()
    response = client.get("/outfits?season=winter")
    assert response.status_code == 200 and "Outfit 3" in response.text
    assert response.text.index("Pullover") < response.text.index("Hemd")
    assert client.get("/outfits?season=rain").status_code == 422
    for _ in range(2):
        response = client.post("/items/2/wear")
    assert response.status_code == 200
    assert response.text.count("Noch nie erfasst") == 3
    assert "<td>1</td>" in response.text


def test_viewer_waits_for_registered_drapes(client):
    assert "fehlen exportierte Modelle" in client.get("/fitting").text
    assert client.get("/fitting/body").status_code == 404
    assert client.get("/fitting/mesh/1").status_code == 404


def test_model_free_mode_rejects_try_on(client, monkeypatch):
    monkeypatch.setenv("CLOSETLENS_MODELS", "0")
    assert client.post("/try-on", data={"ids": "1"}).status_code == 503
    assert "Lokal anprobieren" not in client.get("/outfits").text


def test_try_on_without_a_photo_uses_the_demo_photo(client, tmp_path, monkeypatch):
    from wardrobe.services import try_on
    from wardrobe.storage.database import GarmentStatus, TryOnJob
    picture = tmp_path / "demo.png"
    Image.new("RGB", (4, 4)).save(picture)
    (tmp_path / "model.safetensors").touch()
    monkeypatch.setenv("CLOSETLENS_MODELS", "1")
    monkeypatch.setattr(try_on, "PYTHON", picture)
    monkeypatch.setattr(try_on, "WEIGHTS", tmp_path)
    monkeypatch.setattr(try_on, "EXAMPLE", picture)
    with Session(client.engine) as session:
        session.add(Garment(id=1, category="shirt", photo_path="x", cutout_path=str(picture), status=GarmentStatus.DONE))
        session.commit()
    # Written by hand: the test client leaves out empty file fields, a browser sends them like this.
    body = (
        '--X\r\nContent-Disposition: form-data; name="ids"\r\n\r\n1\r\n'
        '--X\r\nContent-Disposition: form-data; name="portrait"; filename=""\r\n'
        'Content-Type: application/octet-stream\r\n\r\n\r\n--X--\r\n'
    )
    response = client.post("/try-on", content=body, follow_redirects=False,
                           headers={"content-type": "multipart/form-data; boundary=X"})
    assert response.status_code == 303
    with Session(client.engine) as session:
        job = session.exec(select(TryOnJob)).one()
    assert (tmp_path / "try_on" / job.id / "person.jpg").is_file()


def test_published_dress_can_be_selected(client, tmp_path):
    from wardrobe.storage.database import GarmentStatus
    folder = tmp_path / "fitting"
    folder.mkdir()
    for name in ("body.glb", "1.glb"):
        (folder / name).touch()
    with Session(client.engine) as session:
        session.add(Garment(id=1, category="dress", photo_path="x", status=GarmentStatus.DONE))
        session.commit()
    html = client.get("/fitting").text
    assert '<option value="/fitting/mesh/1" selected>' in html
    assert "data-dress" in html


def test_huge_portrait_is_rejected(client, tmp_path, monkeypatch):
    from wardrobe.services import try_on
    from wardrobe.storage.database import GarmentStatus
    picture = tmp_path / "demo.png"
    Image.new("RGB", (4, 4)).save(picture)
    (tmp_path / "model.safetensors").touch()
    monkeypatch.setenv("CLOSETLENS_MODELS", "1")
    monkeypatch.setattr(try_on, "PYTHON", picture)
    monkeypatch.setattr(try_on, "WEIGHTS", tmp_path)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 4)  # 16 pixels are more than twice the limit
    with Session(client.engine) as session:
        session.add(Garment(id=1, category="shirt", photo_path="x", cutout_path=str(picture), status=GarmentStatus.DONE))
        session.commit()
    response = client.post("/try-on", data={"ids": "1"}, files={"portrait": ("p.jpeg", photo_bytes(), "image/jpeg")})
    assert response.status_code == 422


@pytest.mark.parametrize("query, found", [
    ("Hemd", True), ("rotes Hemd", True), ("Hemd rot", True), ("red shirt", True), ("gestreiftes", True),
    ("blaues Hemd", False), ("rote Hose", False), ("  ", True), ("Hemden", True), ("Hosen", False),
])
def test_search_without_a_model_matches_every_word(client, query, found):
    app.dependency_overrides[get_embedder] = lambda: None
    with Session(client.engine) as session:
        session.add(Garment(id=1, category="shirt", main_color="red", pattern="striped", photo_path="x"))
        session.commit()
    assert ('id="garment-1"' in client.get("/", params={"q": query}).text) == found


def test_edited_garment_polls_until_its_image_arrives_or_fails(client):
    from wardrobe.storage.database import GarmentStatus
    with Session(client.engine) as session:
        session.add(Garment(id=1, category="shirt", photo_path="x", status=GarmentStatus.DONE))
        session.add(Garment(id=2, category="shirt", photo_path="x", status=GarmentStatus.DONE, image_failed=True))
        session.add(Garment(id=3, category="shirt", photo_path="x", cutout_path="a.png", status=GarmentStatus.DONE))
        session.commit()
    assert "hx-get" in client.get("/items/1/icon").text
    failed = client.get("/items/2/icon").text
    assert "hx-get" not in failed and "Fehler" in failed
    assert "hx-get" not in client.get("/items/3/icon").text


@pytest.mark.parametrize("query", ["beiges Kleid", "beige Kleider", "Kleid beige", "beiger"])
def test_search_without_a_model_knows_words_ending_in_e(client, query):
    app.dependency_overrides[get_embedder] = lambda: None
    with Session(client.engine) as session:
        session.add(Garment(id=1, category="dress", main_color="beige", photo_path="x"))
        session.add(Garment(id=2, category="pants", main_color="blue", photo_path="x"))
        session.commit()
    html = client.get("/", params={"q": query}).text
    assert 'id="garment-1"' in html and 'id="garment-2"' not in html
    assert 'id="garment-2"' in client.get("/", params={"q": "blaue Hosen"}).text


@pytest.fixture
def try_on_installed(tmp_path, monkeypatch):
    """The try-on seems to be set up and has a demo person. Nothing is rendered, because no worker runs."""
    from wardrobe.services import try_on
    demo = tmp_path / "demo.png"
    Image.new("RGB", (8, 4)).save(demo)
    (tmp_path / "model.safetensors").touch()
    monkeypatch.setenv("CLOSETLENS_MODELS", "1")
    monkeypatch.setattr(try_on, "PYTHON", demo)
    monkeypatch.setattr(try_on, "WEIGHTS", tmp_path)
    monkeypatch.setattr(try_on, "EXAMPLE", demo)


def queued_job(client, tmp_path):
    """(size of the person photo, layers) of the only job."""
    from wardrobe.storage.database import TryOnJob
    with Session(client.engine) as session:
        folder = tmp_path / "try_on" / session.exec(select(TryOnJob)).one().id
    with Image.open(folder / "person.jpg") as person:
        return person.size, json.loads((folder / "layers.json").read_text())


def add_garments(client, tmp_path, *categories):
    from wardrobe.storage.database import GarmentStatus
    Image.new("RGBA", (4, 4)).save(tmp_path / "cutout.png")
    with Session(client.engine) as session:
        for key, category in enumerate(categories, start=1):
            session.add(Garment(id=key, category=category, photo_path="x", cutout_path=str(tmp_path / "cutout.png"),
                                status=GarmentStatus.DONE))
        session.commit()


def test_twin_page_without_the_model_file(client):
    assert "scripts.build_twin" in client.get("/twin").text
    assert client.get("/twin/model").status_code == 404


def test_twin_page_with_the_model_file(client, tmp_path):
    (tmp_path / "twin").mkdir()
    (tmp_path / "twin/model.json").write_text("{}")
    assert 'id="twin-form"' in client.get("/twin").text
    assert client.get("/twin/model").json() == {}


def test_own_photo_is_saved_replaced_and_deleted(client):
    assert client.get("/twin/photo").status_code == 404
    client.post("/twin/photo", files={"photo": ("me.jpeg", photo_bytes(), "image/jpeg")})
    saved = client.get("/twin/photo")
    assert saved.headers["cache-control"] == "no-store"
    assert client.post("/twin/photo", files={"photo": ("me.jpeg", b"not a photo")}).status_code == 422
    assert client.get("/twin/photo").content == saved.content  # the bad upload did not destroy the good photo
    client.post("/twin/photo/delete")
    assert client.get("/twin/photo").status_code == 404
    assert client.post("/twin/photo/delete", follow_redirects=False).status_code == 303


def test_sideways_phone_photo_is_stored_upright(client):
    buffer, exif = BytesIO(), Image.Exif()
    exif[0x0112] = 6  # orientation: turn by 90 degrees to display
    Image.new("RGB", (40, 20)).save(buffer, format="JPEG", exif=exif)
    client.post("/twin/photo", files={"photo": ("me.jpeg", buffer.getvalue(), "image/jpeg")})
    with Image.open(BytesIO(client.get("/twin/photo").content)) as image:
        assert image.size == (20, 40) and not image.getexif()


@pytest.mark.parametrize("region, own, shown", [
    ("tops", "", ["tops"]),
    ("tops", "2", ["bottoms", "tops"]),       # own pants with the new top
    ("tops", "1", ["tops"]),                  # the new top replaces the own one
    ("one-pieces", "2", ["one-pieces"]),      # a dress replaces everything
])
def test_shop_garment_with_own_garments(client, tmp_path, try_on_installed, region, own, shown):
    add_garments(client, tmp_path, "shirt", "pants")
    client.post("/twin/photo", files={"photo": ("me.jpeg", photo_bytes(), "image/jpeg")})
    response = client.post(
        "/try-on", data={"ids": own, "region": region, "photo_type": "model"},
        files={"shop_photo": ("shop.jpeg", photo_bytes(), "image/jpeg")}, follow_redirects=False,
    )
    assert response.status_code == 303
    size, layers = queued_job(client, tmp_path)
    assert size == (4, 4)  # the saved photo, not the demo person (8 x 4)
    assert [layer["category"] for layer in layers] == shown
    assert [layer["photo_type"] for layer in layers] == ["flat-lay"] * (len(shown) - 1) + ["model"]


@pytest.mark.parametrize("data, files", [
    ({"ids": ""}, {}),
    ({"region": "hats"}, {"shop_photo": ("shop.jpeg", photo_bytes())}),
    ({}, {"shop_photo": ("shop.jpeg", b"not a photo")}),
])
def test_useless_try_on_requests_leave_nothing_behind(client, tmp_path, try_on_installed, data, files):
    assert client.post("/try-on", data=data, files=files).status_code == 422
    assert not list((tmp_path / "try_on").glob("*"))


def test_broken_upload_is_refused_and_not_saved(client, tmp_path):
    for path in ("/upload", "/garments"):
        assert client.post(path, files={"photo": ("photo.jpeg", b"not a photo", "image/jpeg")}).status_code == 422
    truncated = photo_bytes()[:-60]
    assert client.post("/upload", files={"photo": ("photo.jpeg", truncated, "image/jpeg")}).status_code == 422
    assert client.get("/garments").json() == []
    assert not (tmp_path / "originals").exists()


def test_forms_from_other_websites_are_refused(client):
    photo = {"photo": ("me.jpeg", photo_bytes(), "image/jpeg")}
    for origin in ("https://evil.example", "null"):
        assert client.post("/twin/photo", files=photo, headers={"origin": origin}).status_code == 403
    assert client.get("/twin/photo").status_code == 404
    client.post("/twin/photo", files=photo, headers={"origin": "http://testserver"})
    assert client.get("/twin/photo").status_code == 200


def test_people_get_a_readable_error_page(client):
    page = client.get("/items/99", headers={"accept": "text/html"})
    assert page.status_code == 404 and "Hoppla" in page.text
    broken = client.post("/twin/photo", files={"photo": ("me.jpeg", b"x")}, headers={"accept": "text/html"})
    assert broken.status_code == 422 and "JPEG oder PNG" in broken.text
    assert client.get("/items/99").json() == {"detail": "Garment not found"}


def test_edit_form_preselects_nothing_before_recognition(client):
    upload(client)
    assert client.get("/items/1").text.count("Bitte wählen") == 3
    client.post("/items/1", data={"category": "shirt", "main_color": "red", "pattern": "solid"})
    assert "Bitte wählen" not in client.get("/items/1").text


def test_blank_search_shows_everything(client):
    upload(client)  # has no embedding yet, so a real search could not find it
    assert 'id="garment-1"' in client.get("/", params={"q": "  "}).text


def test_transparent_shop_picture_gets_a_white_background(client, tmp_path, try_on_installed):
    from wardrobe.storage.database import TryOnJob
    buffer = BytesIO()
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(buffer, format="PNG")
    client.post("/try-on", files={"shop_photo": ("shop.png", buffer.getvalue(), "image/png")})
    with Session(client.engine) as session:
        folder = tmp_path / "try_on" / session.exec(select(TryOnJob)).one().id
    with Image.open(folder / "garment.jpg") as image:
        assert image.getpixel((4, 4)) == (255, 255, 255)


def test_finished_try_on_is_listed_and_can_be_deleted(client, tmp_path, try_on_installed):
    from wardrobe.storage.database import GarmentStatus, TryOnJob
    page = client.post("/try-on", files={"shop_photo": ("shop.jpeg", photo_bytes(), "image/jpeg")}).url.path
    folder = tmp_path / "try_on" / page.rsplit("/", 1)[1]
    assert client.get(f"{page}/result").status_code == 404

    def set_status(status):
        with Session(client.engine) as session:
            session.exec(select(TryOnJob)).one().status = status
            session.commit()

    set_status(GarmentStatus.PROCESSING)
    assert client.post(f"{page}/delete").status_code == 409
    set_status(GarmentStatus.DONE)
    Image.new("RGB", (4, 4)).save(folder / "result.png")
    assert client.get(f"{page}/result").headers["cache-control"] == "no-store"
    assert f"{page}/result" in client.get("/twin").text
    client.post(f"{page}/delete")
    assert not folder.exists()
    assert client.get(page).status_code == 404
    assert page not in client.get("/twin").text
