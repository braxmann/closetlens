"""Rank wearable combinations using the attributes available on a fresh wardrobe."""
from datetime import date
from heapq import nlargest
from itertools import chain, product
from typing import Literal

import numpy as np

from wardrobe.storage.database import Garment

Season = Literal["spring", "summer", "autumn", "winter"]
TOPS = {"t-shirt", "shirt", "sweater"}
BOTTOMS = {"shorts", "pants", "skirt"}
NEUTRAL = {"black", "white", "gray", "beige", "brown"}
PREFERRED = {
    "spring": {"shirt", "pants", "skirt"},
    "summer": {"t-shirt", "shorts", "skirt", "dress"},
    "autumn": {"shirt", "sweater", "pants"},
    "winter": {"sweater", "pants"},
}


def current_season(today: date) -> Season:
    return ("winter", "spring", "summer", "autumn")[(today.month % 12) // 3]


def suggestions(garments: list[Garment], season: Season) -> list[tuple[Garment, ...]]:
    tops = [g for g in garments if g.category in TOPS]
    bottoms = [g for g in garments if g.category in BOTTOMS]
    dresses = [(g,) for g in garments if g.category == "dress"]
    shoes = [g for g in garments if g.category == "shoes"]
    jackets = [g for g in garments if g.category == "jacket"] if season != "summer" else []

    def outfits():
        for base in chain(product(tops, bottoms), dresses):
            for jacket, shoe in product(jackets or [None], shoes or [None]):
                yield base + tuple(g for g in (jacket, shoe) if g is not None)

    def score(parts):
        seasonal = sum(g.category in PREFERRED[season] for g in parts)
        colors = {g.main_color for g in parts if g.main_color} - NEUTRAL
        styles = {g.formality for g in parts}
        rules = 2 * seasonal - max(0, len(colors) - 1) - ("formal" in styles and "casual" in styles)
        similarity = 0.0
        if len(parts) >= 2:
            a, b = parts[:2]
            if a.embedding and b.embedding and a.embedding_model == b.embedding_model:
                left = np.frombuffer(a.embedding, dtype=np.float32)
                right = np.frombuffer(b.embedding, dtype=np.float32)
                if left.shape == right.shape:
                    similarity = float(left @ right)
        return rules, similarity

    return nlargest(3, outfits(), key=score)
