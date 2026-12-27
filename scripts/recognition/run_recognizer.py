"""Run an attribute recognizer over every image of the test (or validation) set and store its answers.

Each answer is appended as one JSON line to data/evaluation/<run>.jsonl (<run>_validation.jsonl) as soon as
it arrives, so an interrupted run continues where it stopped when started again.

Run from the project root:
    .venv/bin/python -m scripts.recognition.run_recognizer --model qwen2.5vl:3b
    .venv/bin/python -m scripts.recognition.run_recognizer --recognizer zero-shot --model hf-hub:Marqo/marqo-fashionSigLIP
    .venv/bin/python -m scripts.recognition.run_recognizer --recognizer probe --model hf-hub:Marqo/marqo-fashionSigLIP --run probe
        (needs the probes from: python -m scripts.recognition.train_probe --save)
    .venv/bin/python -m scripts.recognition.run_recognizer --recognizer finetuned:marqo-last2-ls --model hf-hub:Marqo/marqo-fashionSigLIP --run finetuned
        (needs data/models/finetune_marqo-last2-ls.pt from scripts.recognition.finetune)
    add --set validation while tuning prompts or class texts
"""
import argparse

import pandas as pd

from wardrobe.evaluation.dataset import SET_PATHS, load_images
from wardrobe.evaluation.runs import record_answers, result_path, unanswered
from wardrobe.models.embedder import short_name
from wardrobe.models.recognizers import make_recognizer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--recognizer", default="ollama",
                        help="ollama, zero-shot, probe or finetuned:<run> (e.g. finetuned:marqo-last2-ls)")
    parser.add_argument("--model", default="qwen2.5vl:3b", help="Ollama model or open_clip model name")
    parser.add_argument("--run", help="name of the result file, defaults to the model name")
    parser.add_argument("--set", choices=SET_PATHS, default="test", help="which frozen sample to run on")
    args = parser.parse_args()

    output = result_path(args.run or short_name(args.model), args.set)
    ids = sorted(int(id) for id in pd.read_parquet(SET_PATHS[args.set])["id"].unique())
    todo = unanswered(ids, output)
    print(f"{len(ids)} {args.set} images, {len(ids) - len(todo)} already done, {len(todo)} to go -> {output}", flush=True)
    if todo:
        images = load_images(todo)
        record_answers(todo, images.get, make_recognizer(args.recognizer, args.model), args.model, output)


if __name__ == "__main__":
    main()
