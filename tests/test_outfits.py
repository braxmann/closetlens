import numpy as np

from wardrobe.services.outfits import suggestions
from wardrobe.storage.database import Garment


def wardrobe(*categories) -> list[Garment]:
    vector = np.array([1.0, 0.0], dtype=np.float32).tobytes()
    return [Garment(id=i, category=category, main_color="black", photo_path="x", embedding=vector, embedding_model="m")
            for i, category in enumerate(categories, 1)]


def test_accessories_do_not_repeat_the_same_clothes():
    garments = wardrobe("t-shirt", "t-shirt", "shorts", "shorts", "shoes", "shoes", "shoes")
    outfits = suggestions(garments, "summer")
    assert len({(top.id, bottom.id) for top, bottom, _ in outfits}) == 3


def test_dress_is_suggested_in_summer_but_not_in_winter():
    garments = wardrobe("t-shirt", "t-shirt", "shorts", "shorts", "dress")
    assert [parts[0].category for parts in suggestions(garments, "summer")].count("dress") == 1
    garments = wardrobe("sweater", "sweater", "pants", "pants", "dress")
    assert all(parts[0].category != "dress" for parts in suggestions(garments, "winter"))


def test_only_dresses_and_empty_wardrobe():
    assert len(suggestions(wardrobe("dress", "dress"), "summer")) == 2
    assert suggestions([], "summer") == []


def test_no_sweater_in_summer_unless_it_is_the_only_top():
    outfits = suggestions(wardrobe("sweater", "shirt", "pants"), "summer")
    assert [[g.category for g in parts] for parts in outfits] == [["shirt", "pants"]]
    assert len(suggestions(wardrobe("sweater", "pants"), "summer")) == 1
