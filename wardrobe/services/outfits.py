"""Rank wearable combinations using the attributes available on a fresh wardrobe."""
from datetime import date
from heapq import nlargest
from itertools import product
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


def distinct(garments: list[Garment]) -> list[Garment]:
    """One garment per look: neutral shoes of the same style are interchangeable for the rules below."""
    looks = {}
    for garment in garments:
        looks.setdefault((None if garment.main_color in NEUTRAL else garment.main_color, garment.formality), garment)
    return list(looks.values())


def rules(parts: tuple[Garment, ...], season: Season) -> int:
    """Points for the season, minus points for clashing colours and styles."""
    # A dress replaces a top and a bottom, so it counts for both.
    seasonal = sum((2 if g.category == "dress" else 1) for g in parts if g.category in PREFERRED[season])
    colors = {g.main_color for g in parts if g.main_color} - NEUTRAL
    styles = {g.formality for g in parts}
    return 2 * seasonal - max(0, len(colors) - 1) - ("formal" in styles and "casual" in styles)


def similarity(parts: tuple[Garment, ...]) -> float:
    """How alike the first two garments look, 0 if that is unknown."""
    if len(parts) < 2:
        return 0.0
    a, b = parts[:2]
    if not a.embedding or not b.embedding or a.embedding_model != b.embedding_model:
        return 0.0
    left, right = (np.frombuffer(g.embedding, dtype=np.float32) for g in (a, b))
    return float(left @ right) if left.shape == right.shape else 0.0


def suggestions(garments: list[Garment], season: Season) -> list[tuple[Garment, ...]]:
    """The three best outfits. Every pair of clothes appears at most once, with its best jacket and shoes."""
    tops = [g for g in garments if g.category in TOPS]
    if season == "summer":
        # Too warm, like jackets below, unless the wardrobe has nothing else.
        tops = [g for g in tops if g.category != "sweater"] or tops
    bottoms = [g for g in garments if g.category in BOTTOMS]
    shoes = [g for g in garments if g.category == "shoes"]
    jackets = [g for g in garments if g.category == "jacket"] if season != "summer" else []

    def score(parts):
        return rules(parts, season), similarity(parts)

    def best_variant(base, jackets, shoes, key):
        """One variant per base, so the same clothes with other shoes cannot fill several places."""
        extras = product(jackets or [None], shoes or [None])
        return max((base + tuple(g for g in extra if g is not None) for extra in extras), key=key)

    # A wardrobe has thousands of pairs. Only looks that differ are tried with them, and only by the rules, because
    # the similarity of a top and its bottom does not depend on the shoes.
    looks = distinct(jackets), distinct(shoes)
    pairs = [best_variant(pair, *looks, key=lambda parts: rules(parts, season)) for pair in product(tops, bottoms)]
    dresses = [best_variant((g,), jackets, shoes, key=score) for g in garments if g.category == "dress"]

    best = nlargest(3, pairs + dresses, key=score)
    # A dress alone has no top-bottom similarity and would lose every tie, so it gets the last place on equal rules.
    if dresses and not any(parts[0].category == "dress" for parts in best):
        dress = max(dresses, key=score)
        if rules(dress, season) >= rules(best[-1], season):
            best[-1] = dress
    return best
