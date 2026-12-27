"""Choose the attribute recognizer: one by name for measurements, the best available one for the app.

The model modules are imported inside the functions, so a run with a VLM needs no torch.
"""
import logging
from pathlib import Path

from wardrobe.models.attribute_recognizer import AttributeRecognizer, OllamaAttributeRecognizer
from wardrobe.models.embedder import Embedder, OpenClipEmbedder

logger = logging.getLogger(__name__)

MODELS_DIR = Path("data/models")


def finetuned_path(run: str) -> Path:
    """Written by scripts/recognition/finetune.py."""
    return MODELS_DIR / f"finetune_{run}.pt"


# M6: Marqo with the last 2 blocks fine-tuned, the winner on the test set (see docs/auswertung.md).
# data/ is not in git, so on a fresh machine the file has to be trained or copied first.
BEST_CHECKPOINT = finetuned_path("marqo-last2-ls")


def make_recognizer(kind: str, model: str) -> AttributeRecognizer:
    """kind is "ollama", "zero-shot", "probe" or "finetuned:<run>", model the name for Ollama or open_clip."""
    if kind == "ollama":
        return OllamaAttributeRecognizer(model)
    if kind == "zero-shot":
        from wardrobe.models.zero_shot import ZeroShotAttributeRecognizer
        return ZeroShotAttributeRecognizer(OpenClipEmbedder(model))
    if kind == "probe":
        from wardrobe.models.probe import ProbeAttributeRecognizer
        from wardrobe.training.linear_probe import load_probes, probes_path
        _, probes = load_probes(probes_path(model))
        return ProbeAttributeRecognizer(OpenClipEmbedder(model), probes)
    if kind.startswith("finetuned:"):
        from wardrobe.models.finetuned import FinetunedAttributeRecognizer
        # The original embedder answers pattern and material.
        return FinetunedAttributeRecognizer(finetuned_path(kind.removeprefix("finetuned:")), OpenClipEmbedder(model))
    raise ValueError(f"Unknown recognizer: {kind}")


def best_local_recognizer(embedder: Embedder) -> AttributeRecognizer:
    """The fine-tuned model if its checkpoint exists, otherwise zero-shot (no training needed, a bit less accurate).

    The brand stays empty in both cases: only the VLM could read it, and it is entered by hand in the detail view.
    """
    if BEST_CHECKPOINT.exists():
        from wardrobe.models.finetuned import FinetunedAttributeRecognizer
        return FinetunedAttributeRecognizer(BEST_CHECKPOINT, embedder)
    from wardrobe.models.zero_shot import ZeroShotAttributeRecognizer
    logger.warning("%s not found, falling back to zero-shot attribute recognition", BEST_CHECKPOINT)
    return ZeroShotAttributeRecognizer(embedder)
