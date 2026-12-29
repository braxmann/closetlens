"""Let a recognizer answer many images. An interrupted run continues where it stopped."""
import json
import time
from collections.abc import Callable, Sequence
from pathlib import Path

import pandas as pd
from PIL import Image

from wardrobe.models.attribute_recognizer import AttributeRecognizer

RESULTS_DIR = Path("data/evaluation")


def result_path(run: str, set_name: str) -> Path:
    suffix = "" if set_name == "test" else f"_{set_name}"
    return RESULTS_DIR / f"{run}{suffix}.jsonl"


def unanswered(ids: Sequence, output: Path) -> list:
    if not output.exists():
        return list(ids)
    done = {json.loads(line)["id"] for line in output.read_text(encoding="utf-8").splitlines()}
    return [id for id in ids if id not in done]


def record_answers(
    ids: Sequence, load: Callable[..., Image.Image], recognizer: AttributeRecognizer, model: str, output: Path,
) -> None:
    """Append one JSON line per image to output as soon as its answer is there. load(id) returns the image."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as file:
        for number, id in enumerate(ids, start=1):
            image = load(id)
            record: dict = {"id": id, "model": model}
            start = time.perf_counter()  # the recognition only, without loading or cutting out
            try:
                record["prediction"] = recognizer.recognize_attributes(image).model_dump()
            except Exception as error:  # noqa: BLE001 - a broken answer is a result too, not a reason to stop the run
                record["error"] = f"{type(error).__name__}: {error}"
            record["seconds"] = round(time.perf_counter() - start, 3)
            file.write(json.dumps(record) + "\n")
            file.flush()
            if number % 100 == 0 or number == len(ids):
                print(f"{number}/{len(ids)}", flush=True)


def report_block(title: str, table: pd.DataFrame) -> str:
    """A table as a section of a Markdown report."""
    return f"## {title}\n\n```\n{table.to_string(float_format=lambda value: f'{value:.2f}')}\n```\n"
