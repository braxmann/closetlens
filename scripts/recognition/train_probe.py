"""Train a linear probe per attribute on the cached features and measure it on the validation set.

Run from the project root: .venv/bin/python -m scripts.recognition.train_probe
Needs data/features/<model>.npz from scripts.recognition.cache_features.
With --save, the best probe per attribute is written to data/models/ - but only if it beats zero-shot.
"""
import argparse

import pandas as pd

from wardrobe.evaluation.dataset import VALIDATION_SET_PATH, load_training_products
from wardrobe.evaluation.split import ATTRIBUTE_MAPS
from wardrobe.models.embedder import MARQO
from wardrobe.training.features import features_path, load_features
from wardrobe.training.linear_probe import (
    ZERO_SHOT_ACCURACY, accuracy, probes_path, rows_for, save_probes, train_probe,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=MARQO)
    # Several values = grid search. Log scale: 0.01 -> 0.1 can matter as much as 10 -> 100.
    parser.add_argument("--C", type=float, nargs="+", default=[0.001, 0.01, 0.1, 1, 10, 100])
    parser.add_argument("--save", action="store_true", help="store the probes that beat zero-shot")
    args = parser.parse_args()

    ids, vectors = load_features(features_path(args.model))
    train = load_training_products()
    validation_set = pd.read_parquet(VALIDATION_SET_PATH)

    winners = {}  # attribute -> best probe, only for attributes where it beats zero-shot
    for attribute in ATTRIBUTE_MAPS:
        # Training: every training product with a label for this attribute (not balanced: real class sizes).
        labeled = train.dropna(subset=[attribute])
        X_train, y_train = rows_for(ids, vectors, labeled["id"].to_numpy()), labeled[attribute].to_numpy()
        # Validation: the same balanced sample the zero-shot texts were tuned on.
        sample = validation_set[validation_set["attribute"] == attribute]
        X_val, y_val = rows_for(ids, vectors, sample["id"].to_numpy()), sample["label"].to_numpy()

        print(f"\n{attribute}: {len(y_train)} training products, zero-shot {ZERO_SHOT_ACCURACY[attribute]:.2f} on validation")
        best_score, best_model, best_C = -1.0, None, None
        # The data stay the same, only the training is repeated for every C.
        for C in args.C:
            model = train_probe(X_train, y_train, C=C)
            score = accuracy(model, X_val, y_val)
            print(f"  C={C:<7} train {accuracy(model, X_train, y_train):.3f}  validation {score:.3f}")
            if score > best_score:
                best_score, best_model, best_C = score, model, C

        # The choice is made on the validation set only; the test set stays untouched for the final comparison.
        if best_score > ZERO_SHOT_ACCURACY[attribute]:
            winners[attribute] = best_model
            print(f"  -> probe (C={best_C}, {best_score:.3f}) beats zero-shot")
        else:
            print(f"  -> zero-shot stays ({ZERO_SHOT_ACCURACY[attribute]:.2f} >= {best_score:.3f})")

    if args.save:
        path = probes_path(args.model)
        save_probes(path, args.model, winners)
        print(f"\nSaved probes for {sorted(winners)} to {path}")


if __name__ == "__main__":
    main()
