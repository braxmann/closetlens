"""Measure recognition on own phone photos, the way the app sees them (cut out first).

Put one JPEG or PNG per garment into data/phone/photos/, then run from the project root:
    python -m scripts.recognition.phone_photos labels
        writes data/phone/labels.csv; fill in category, main_color and formality by hand, before looking at any answer
    python -m scripts.recognition.phone_photos run --run finetuned --recognizer finetuned:marqo-last2-ls
    python -m scripts.recognition.phone_photos run --run zero-shot --recognizer zero-shot
        add --raw to skip the cut-out, to see how much it helps
    python -m scripts.recognition.phone_photos report --run finetuned

Everything stays in data/, which is not in git. An interrupted run continues where it stopped.
"""
import argparse
from collections.abc import Callable
from pathlib import Path
from typing import get_args

import pandas as pd
from PIL import Image

from wardrobe.evaluation.metrics import NULL, confusion, join, load_predictions, per_class, summary
from wardrobe.evaluation.runs import record_answers, report_block, unanswered
from wardrobe.images import on_white, open_upright
from wardrobe.models.attributes import Category, Color, Formality
from wardrobe.models.embedder import MARQO
from wardrobe.models.recognizers import make_recognizer

PHONE_DIR = Path("data/phone")
ALLOWED = {"category": get_args(Category), "main_color": get_args(Color), "formality": get_args(Formality)}


def find_photos(phone_dir: Path) -> list[Path]:
    files = sorted((phone_dir / "photos").glob("*"))
    heic = [file.name for file in files if file.suffix.lower() in (".heic", ".heif")]
    if heic:
        raise SystemExit(f"{len(heic)} HEIC photos, e.g. {heic[0]}. Export them as JPEG first.")
    photos = [file for file in files if file.suffix.lower() in (".jpg", ".jpeg", ".png")]
    if not photos:
        raise SystemExit(f"No photos in {phone_dir / 'photos'}")
    return photos


def update_labels(phone_dir: Path) -> pd.DataFrame:
    """Add a line for every new photo. Labels that are already filled in stay untouched."""
    path = phone_dir / "labels.csv"
    columns = ["photo", *ALLOWED]
    labels = read_labels(phone_dir) if path.exists() else pd.DataFrame(columns=columns)
    known = set(labels["photo"])
    new = [{"photo": photo.name} for photo in find_photos(phone_dir) if photo.name not in known]
    labels = pd.concat([labels, pd.DataFrame(new, columns=columns)]).fillna("")
    labels.to_csv(path, index=False)
    return labels


def read_labels(phone_dir: Path) -> pd.DataFrame:
    # sep=None: a German Excel saves CSV files with semicolons. utf-8-sig also drops Excel's byte order mark.
    labels = pd.read_csv(phone_dir / "labels.csv", sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    return labels.fillna("").apply(lambda column: column.str.strip())


def make_test_set(labels: pd.DataFrame) -> pd.DataFrame:
    """The long format of the studio test set: one row per labelled attribute. Empty labels are left out."""
    rows = []
    for attribute, allowed in ALLOWED.items():
        for photo, label in zip(labels["photo"], labels[attribute]):
            if not label:
                continue
            if label not in allowed:
                raise SystemExit(f"{photo}: {attribute} '{label}' is unknown. Allowed: {', '.join(allowed)}")
            rows.append({"attribute": attribute, "id": photo, "label": label})
    if not rows:
        raise SystemExit("labels.csv has no labels yet")
    return pd.DataFrame(rows)


def load_photo(path: Path) -> Image.Image:
    return on_white(open_upright(path))


def make_cutter(phone_dir: Path) -> Callable[[str], Image.Image]:
    """Cut out with the app's model. Kept on disk, so a second recognizer sees exactly the same images."""
    from wardrobe.models.background_remover import RembgBackgroundRemover

    folder = phone_dir / "cutouts"
    folder.mkdir(exist_ok=True)
    remover = None

    def cut_out(name: str) -> Image.Image:
        nonlocal remover
        path = folder / f"{name}.png"
        if not path.exists():
            remover = remover or RembgBackgroundRemover("birefnet-general")
            remover.rem_background(load_photo(phone_dir / "photos" / name)).save(path)
        with Image.open(path) as image:
            image.load()
            return image

    return cut_out


def make_report(run_name: str, test_set: pd.DataFrame, predictions: pd.DataFrame) -> str:
    joined = join(test_set, predictions)
    sections = [
        f"# Phone photos: {run_name}\n",
        report_block("Summary (accuracy and macro-F1 on answered cases)", summary(joined)),
    ]
    for attribute in joined["attribute"].unique():
        # Without any answer there is nothing to split into classes.
        if (joined.loc[joined["attribute"] == attribute, "prediction"] != NULL).any():
            sections.append(report_block(f"{attribute}: per class", per_class(joined, attribute)))
            sections.append(report_block(f"{attribute}: confusion matrix", confusion(joined, attribute)))
    wrong = joined[joined["prediction"] != joined["label"]]
    if len(wrong):
        sections.append(report_block("Wrong or missing answers", wrong[["id", "attribute", "label", "prediction"]].set_index("id")))
    return "\n".join(sections)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("labels", help="create or extend labels.csv")
    run_parser = commands.add_parser("run", help="let a recognizer answer every photo")
    run_parser.add_argument("--run", required=True, help="name of the result file")
    run_parser.add_argument("--recognizer", required=True, help="ollama, zero-shot, probe or finetuned:<run>")
    run_parser.add_argument("--model", help="defaults to Marqo, or qwen2.5vl:3b with ollama")
    run_parser.add_argument("--raw", action="store_true", help="use the photo without cutting it out")
    commands.add_parser("report", help="compare answers and labels").add_argument("--run", required=True)
    args = parser.parse_args()

    (PHONE_DIR / "photos").mkdir(parents=True, exist_ok=True)
    if args.command == "labels":
        labels = update_labels(PHONE_DIR)
        print(f"{len(labels)} photos in {PHONE_DIR / 'labels.csv'}")
        for attribute, allowed in ALLOWED.items():
            print(f"  {attribute}: {', '.join(allowed)}")
    elif args.command == "run":
        model = args.model or ("qwen2.5vl:3b" if args.recognizer == "ollama" else MARQO)
        load = (lambda name: load_photo(PHONE_DIR / "photos" / name)) if args.raw else make_cutter(PHONE_DIR)
        photos = [photo.name for photo in find_photos(PHONE_DIR)]
        output = PHONE_DIR / f"{args.run}.jsonl"
        todo = unanswered(photos, output)
        print(f"{len(photos)} photos, {len(todo)} to go -> {output}", flush=True)
        if todo:
            record_answers(todo, load, make_recognizer(args.recognizer, model), model, output)
    else:
        report = make_report(
            args.run, make_test_set(read_labels(PHONE_DIR)), load_predictions(PHONE_DIR / f"{args.run}.jsonl")
        )
        output = PHONE_DIR / f"{args.run}_report.md"
        output.write_text(report, encoding="utf-8")
        print(report)
        print(f"Written to {output}")


if __name__ == "__main__":
    main()
