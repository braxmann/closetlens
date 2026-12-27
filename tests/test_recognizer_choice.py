from pathlib import Path

import pytest

from tests.test_zero_shot import FakeEmbedder
from wardrobe.models import recognizers
from wardrobe.models.zero_shot import ZeroShotAttributeRecognizer


def test_falls_back_to_zero_shot_without_a_checkpoint(monkeypatch):
    # A fresh machine has no data/models/: the server must still start and recognize garments.
    monkeypatch.setattr(recognizers, "BEST_CHECKPOINT", Path("does/not/exist.pt"))

    recognizer = recognizers.best_local_recognizer(FakeEmbedder(set()))

    assert isinstance(recognizer, ZeroShotAttributeRecognizer)


def test_unknown_recognizer_is_an_error():
    with pytest.raises(ValueError, match="zeroshot"):
        recognizers.make_recognizer("zeroshot", "any-model")
