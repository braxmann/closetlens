"""Render one queued outfit with FASHN in its own local environment."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import torch
from fashn_vton import TryOnPipeline
from PIL import Image

from wardrobe.images import on_white


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("weights", type=Path)
    parser.add_argument("--device")
    args = parser.parse_args()
    started = perf_counter()
    pipeline = TryOnPipeline(weights_dir=str(args.weights), device=args.device)
    if pipeline.inference_dtype == torch.bfloat16 and not torch.cuda.is_bf16_supported(including_emulation=False):
        # Older cards such as the RTX 20 series only emulate bfloat16: more than a minute per step instead of 2 seconds.
        pipeline.tryon_model.to(torch.float16)
        pipeline.inference_dtype = torch.float16
    # Shown in the terminal of the server, to see whether the graphics card is used and how close it is to its limit.
    print(f"Try-on on {pipeline.device} with {pipeline.inference_dtype}, loaded in {perf_counter() - started:.0f} s", flush=True)
    with Image.open(args.folder / "person.jpg") as image:
        person = image.convert("RGB")
    for layer in json.loads((args.folder / "layers.json").read_text()):
        with Image.open(layer["path"]) as image:
            garment = on_white(image)
        started = perf_counter()
        # Jobs that were queued before shop photos existed have no photo_type.
        person = pipeline(person_image=person, garment_image=garment, category=layer["category"],
                          garment_photo_type=layer.get("photo_type", "flat-lay"), num_timesteps=20).images[0]
        memory = f", at most {torch.cuda.max_memory_allocated() / 2**30:.1f} GB on the card" if torch.cuda.is_available() else ""
        print(f"{layer['category']}: {perf_counter() - started:.0f} s{memory}", flush=True)
    person.save(args.folder / "result.tmp", format="PNG")
    (args.folder / "result.tmp").replace(args.folder / "result.png")


if __name__ == "__main__":
    main()
