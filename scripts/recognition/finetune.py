"""Partial fine-tuning of the Marqo image tower with one head per attribute, measured on the validation set.

Run from the project root (GPU strongly recommended):
    .venv/bin/python -m scripts.recognition.finetune                      # full run
    .venv/bin/python -m scripts.recognition.finetune --limit 512 --epochs 1   # quick check that everything works
Writes data/evaluation/finetune_<run>.csv (one row per epoch) and the best model to data/models/finetune_<run>.pt.
"""
import argparse
import time
from typing import cast

import numpy as np
import open_clip
import pandas as pd
import torch
from torch import nn
from torch.amp.grad_scaler import GradScaler
from torch.utils.data import DataLoader

from wardrobe.evaluation.dataset import VALIDATION_SET_PATH, load_image_bytes, load_training_products
from wardrobe.evaluation.runs import RESULTS_DIR
from wardrobe.evaluation.split import ATTRIBUTE_MAPS
from wardrobe.models.embedder import MARQO
from wardrobe.models.recognizers import finetuned_path
from wardrobe.training.finetune import (
    MISSING, GarmentDataset, MultiHeadClassifier, SmoothedCrossEntropy, add_lora, balanced_weights, count_parameters,
    encode_labels, encode_validation_labels, eval_transform, freeze_except_last_blocks, train_transform, warmup_cosine,
)

# Linear probe on the validation set (train_probe.py), the numbers to beat.
PROBE = {"category": 0.980, "main_color": 0.826, "formality": 0.940}


def run_epoch(model, loader, criteria, device, optimizer=None, scaler=None, scheduler=None):
    """One pass over the loader. With an optimizer it trains, without one it only measures.

    Returns (mean loss, {attribute: (correct, counted)}).
    """
    training = optimizer is not None
    # train() / eval() switch layers like dropout on and off; the ViT has hardly any, but it is the habit.
    model.train(training)
    total_loss, batches = 0.0, 0
    hits = {attribute: [0, 0] for attribute in criteria}
    # Without gradients when measuring: faster and much less VRAM.
    with torch.set_grad_enabled(training):
        for images, labels in loader:
            images = images.to(device, non_blocking=True)
            # Mixed precision: most calculations in float16, which the RTX 2070's tensor cores run much faster
            # and which halves the memory for activations. Sensitive steps stay in float32 automatically.
            with torch.autocast(device_type=device, dtype=torch.float16, enabled=device == "cuda"):
                outputs = model(images)
            loss = torch.zeros((), device=device)
            for attribute, criterion in criteria.items():
                target = labels[attribute].to(device)
                known = target != MISSING
                if known.any():  # a batch without any label for this attribute would give 0/0 = nan
                    loss = loss + criterion(outputs[attribute].float(), target)
                    predicted = outputs[attribute].argmax(dim=1)
                    hits[attribute][0] += int((predicted[known] == target[known]).sum())
                    hits[attribute][1] += int(known.sum())
            if training:
                optimizer.zero_grad(set_to_none=True)
                # The scaler multiplies the loss before backward(), so tiny float16 gradients do not round to zero,
                # and divides them back before the optimizer step.
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
                scheduler.step()
            total_loss += loss.item()
            batches += 1
    return total_loss / max(batches, 1), hits


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=MARQO)
    parser.add_argument("--run", default="marqo-last2", help="name for the result files")
    parser.add_argument("--method", choices=["blocks", "lora"], default="blocks",
                        help="blocks: the last n ViT blocks learn; lora: small LoRA matrices in all 12 blocks")
    parser.add_argument("--unfreeze-blocks", type=int, default=2, help="with --method blocks: how many of the 12 learn")
    parser.add_argument("--lora-rank", type=int, default=8)
    parser.add_argument("--lora-alpha", type=float, default=16)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr-heads", type=float, default=1e-3)
    parser.add_argument("--lr-backbone", type=float, help="default: 2e-5 for blocks, 1e-4 for lora")
    parser.add_argument("--label-smoothing", type=float, default=0.0,
                        help="e.g. 0.1: the target is 90 %% the right class, 10 %% spread over all classes")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, help="use only this many training images (quick test)")
    args = parser.parse_args()
    if args.lr_backbone is None:
        # LoRA matrices start at zero like the heads and need bigger steps than pretrained weights. They cannot
        # wreck the model as easily, because together they can only make a low-rank change.
        args.lr_backbone = 1e-4 if args.method == "lora" else 2e-5
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(0)

    # --- Data: the same training products and validation sample as the linear probe ---
    train = load_training_products().sort_values("id")
    if args.limit:
        train = train.sample(n=args.limit, random_state=0).sort_values("id")
    validation_set = pd.read_parquet(VALIDATION_SET_PATH)
    val_ids = np.sort(validation_set["id"].unique())

    # The classes are the labels that occur in training; their order fixes which output number means what.
    classes = {attribute: sorted(train[attribute].dropna().unique()) for attribute in ATTRIBUTE_MAPS}
    train_labels = {a: encode_labels(train[a].to_numpy(), names) for a, names in classes.items()}
    val_labels = encode_validation_labels(validation_set, val_ids, classes)

    print(f"Loading {len(train)} training and {len(val_ids)} validation images ...", flush=True)
    train_data = GarmentDataset(load_image_bytes(train["id"].to_numpy()), train_labels, train_transform())
    val_data = GarmentDataset(load_image_bytes(val_ids), val_labels, eval_transform())
    # Workers decode and augment the next batches on the CPU while the GPU computes the current one.
    loader_options = dict(batch_size=args.batch_size, num_workers=args.workers, pin_memory=device == "cuda",
                          persistent_workers=args.workers > 0)
    train_loader = DataLoader(train_data, shuffle=True, drop_last=True, **loader_options)
    val_loader = DataLoader(val_data, shuffle=False, **loader_options)

    # --- Model: only the image tower of Marqo; the text tower is not needed for classification ---
    clip_model, _, _ = open_clip.create_model_and_transforms(args.model)
    # cast only informs the type checker: open_clip does not declare visual as an nn.Module.
    visual = cast(nn.Module, clip_model.visual)
    del clip_model
    if args.method == "lora":
        add_lora(visual, args.lora_rank, args.lora_alpha)
        what = f"LoRA rank {args.lora_rank} in all blocks + heads"
    else:
        freeze_except_last_blocks(visual, args.unfreeze_blocks)
        what = f"{args.unfreeze_blocks} blocks + heads"
    model = MultiHeadClassifier(visual, feature_dim=768, classes=classes).to(device)
    trainable, total = count_parameters(model)
    print(f"{trainable / 1e6:.2f} M of {total / 1e6:.1f} M weights are trained ({what})")

    weights = {a: balanced_weights(train_labels[a], len(names)).to(device) for a, names in classes.items()}
    # Label smoothing (see SmoothedCrossEntropy) only for training. The validation loss is always measured
    # without smoothing, so its numbers stay comparable between runs.
    criteria = {a: SmoothedCrossEntropy(w, args.label_smoothing) for a, w in weights.items()}
    val_criteria = {a: SmoothedCrossEntropy(w) for a, w in weights.items()}
    # Two learning rates: the new heads start from random numbers and must move a lot; the pretrained blocks
    # only need a nudge, a large step would destroy what they already know ("catastrophic forgetting").
    backbone_parameters = [p for p in model.backbone.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW([
        {"params": model.heads.parameters(), "lr": args.lr_heads},
        {"params": backbone_parameters, "lr": args.lr_backbone},
    ], weight_decay=0.01)
    scheduler = warmup_cosine(optimizer, steps=args.epochs * len(train_loader))
    scaler = GradScaler(enabled=device == "cuda")

    # --- Training ---
    history, best = [], -1.0
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    checkpoint_path = finetuned_path(args.run)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    for epoch in range(1, args.epochs + 1):
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        start = time.perf_counter()
        train_loss, train_hits = run_epoch(model, train_loader, criteria, device, optimizer, scaler, scheduler)
        val_loss, val_hits = run_epoch(model, val_loader, val_criteria, device)
        seconds = time.perf_counter() - start

        row = {"epoch": epoch, "train_loss": train_loss, "val_loss": val_loss}
        for attribute in classes:
            row[f"train_{attribute}"] = train_hits[attribute][0] / max(train_hits[attribute][1], 1)
            row[f"val_{attribute}"] = val_hits[attribute][0] / max(val_hits[attribute][1], 1)
        row["seconds"] = round(seconds)
        row["peak_vram_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 2) if device == "cuda" else 0
        history.append(row)

        scores = "  ".join(f"{a} {row[f'val_{a}']:.3f} (probe {PROBE[a]:.3f})" for a in classes)
        print(f"epoch {epoch}: loss train {train_loss:.3f} val {val_loss:.3f} | {scores} | "
              f"{seconds:.0f} s, {row['peak_vram_gb']} GB VRAM", flush=True)

        # Keep the epoch with the best mean validation accuracy, not simply the last one.
        mean_score = np.mean([row[f"val_{a}"] for a in classes])
        if mean_score > best:
            best = mean_score
            # Everything needed to rebuild the same model before loading the weights (LoRA layers must exist first).
            torch.save({"model": args.model, "classes": classes, "method": args.method,
                        "unfreeze_blocks": args.unfreeze_blocks, "lora_rank": args.lora_rank,
                        "lora_alpha": args.lora_alpha, "label_smoothing": args.label_smoothing,
                        "epoch": epoch, "state_dict": model.state_dict()}, checkpoint_path)
        pd.DataFrame(history).to_csv(RESULTS_DIR / f"finetune_{args.run}.csv", index=False)

    print(f"Best mean validation accuracy {best:.3f}, saved to {checkpoint_path}")


if __name__ == "__main__":
    main()
