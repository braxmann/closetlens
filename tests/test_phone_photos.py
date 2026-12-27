import pandas as pd
import pytest
from PIL import Image

from scripts.recognition.phone_photos import (
    find_photos, load_photo, make_report, make_test_set, read_labels, update_labels,
)
from wardrobe.evaluation.metrics import load_predictions
from wardrobe.evaluation.runs import record_answers, unanswered
from wardrobe.models.attributes import GarmentAttributes


class FakeRecognizer:
    """Calls everything a blue shirt and fails on green images."""
    def __init__(self):
        self.calls = 0

    def recognize_attributes(self, image):
        self.calls += 1
        if image.getpixel((0, 0))[1] > 100:
            raise ValueError("green")
        return GarmentAttributes(category="shirt", main_color="blue", pattern="solid")


@pytest.fixture
def phone_dir(tmp_path):
    (tmp_path / "photos").mkdir()
    for name, color in {"a.png": "blue", "b.png": "red", "c.png": (0, 200, 0)}.items():
        Image.new("RGB", (4, 4), color).save(tmp_path / "photos" / name)
    return tmp_path


def test_new_photos_keep_existing_labels(phone_dir):
    update_labels(phone_dir)
    # The way a German Excel saves it.
    (phone_dir / "labels.csv").write_text(
        "photo;category;main_color;formality\na.png;shirt;blue;\nb.png;pants;red;\nc.png;;;\n", encoding="utf-8-sig"
    )
    Image.new("RGB", (4, 4)).save(phone_dir / "photos" / "d.png")
    update_labels(phone_dir)
    labels = read_labels(phone_dir).set_index("photo")
    assert labels.loc["b.png", "category"] == "pants"
    assert labels.loc["d.png", "category"] == ""


def test_run_continues_and_report_counts_errors_as_missing(phone_dir):
    output = phone_dir / "fake.jsonl"
    recognizer = FakeRecognizer()
    photos = [photo.name for photo in find_photos(phone_dir)]
    for wanted in (photos[:1], photos):
        todo = unanswered(wanted, output)
        record_answers(todo, lambda name: load_photo(phone_dir / "photos" / name), recognizer, "fake", output)
    assert recognizer.calls == 3

    labels = pd.DataFrame({
        "photo": ["a.png", "b.png", "c.png"],
        "category": ["shirt", "pants", "dress"],
        "main_color": ["blue", "", ""],
        "formality": ["casual", "", ""],
    })
    report = make_report("fake", make_test_set(labels), load_predictions(output))
    category = next(line for line in report.splitlines() if line.startswith("category "))
    assert category.split()[1:4] == ["3", "0.67", "0.50"]  # n, coverage, accuracy
    assert "b.png" in report.split("Wrong or missing answers")[1]


def test_unknown_label_is_rejected():
    labels = pd.DataFrame({"photo": ["a.png"], "category": ["hemd"], "main_color": [""], "formality": [""]})
    with pytest.raises(SystemExit, match="hemd"):
        make_test_set(labels)


def test_heic_photos_are_reported(phone_dir):
    (phone_dir / "photos" / "x.HEIC").touch()
    with pytest.raises(SystemExit, match="HEIC"):
        find_photos(phone_dir)


def test_phone_rotation_is_applied(tmp_path):
    exif = Image.Exif()
    exif[274] = 6  # rotate by 90 degrees
    Image.new("RGB", (8, 4)).save(tmp_path / "p.jpg", exif=exif)
    assert load_photo(tmp_path / "p.jpg").size == (4, 8)
