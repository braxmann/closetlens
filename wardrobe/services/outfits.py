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
    if season == "summer":
        # Too warm, like jackets below, unless the wardrobe has nothing else.
        tops = [g for g in tops if g.category != "sweater"] or tops
    bottoms = [g for g in garments if g.category in BOTTOMS]
    dresses = [(g,) for g in garments if g.category == "dress"]
    shoes = [g for g in garments if g.category == "shoes"]
    jackets = [g for g in garments if g.category == "jacket"] if season != "summer" else []

    def with_accessories(base):
        """The best variant of one base, so the same clothes with other shoes cannot fill several places."""
        variants = product(jackets or [None], shoes or [None])
        return max((base + tuple(g for g in extra if g is not None) for extra in variants), key=score)

    def score(parts):
        # A dress replaces a top and a bottom, so it counts for both.
        seasonal = sum((2 if g.category == "dress" else 1) for g in parts if g.category in PREFERRED[season])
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

    best = nlargest(3, map(with_accessories, chain(product(tops, bottoms), dresses)), key=score)
    # A dress alone has no top-bottom similarity and would lose every tie, so it gets the last place on equal rules.
    if dresses and not any(parts[0].category == "dress" for parts in best):
        dress = max(map(with_accessories, dresses), key=score)
        if score(dress)[0] >= score(best[-1])[0]:
            best[-1] = dress
    return best
