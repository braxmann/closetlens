"""Render one queued outfit with FASHN in its own local environment."""
import argparse
import json
from pathlib import Path

from fashn_vton import TryOnPipeline
from PIL import Image

from wardrobe.images import on_white


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("weights", type=Path)
    parser.add_argument("--device")
    args = parser.parse_args()
    pipeline = TryOnPipeline(weights_dir=str(args.weights), device=args.device)
    with Image.open(args.folder / "person.jpg") as image:
        person = image.convert("RGB")
    for layer in json.loads((args.folder / "layers.json").read_text()):
        with Image.open(layer["path"]) as image:
            garment = on_white(image)
        # Jobs that were queued before shop photos existed have no photo_type.
        person = pipeline(person_image=person, garment_image=garment, category=layer["category"],
                          garment_photo_type=layer.get("photo_type", "flat-lay"), num_timesteps=20).images[0]
    person.save(args.folder / "result.tmp", format="PNG")
    (args.folder / "result.tmp").replace(args.folder / "result.png")


if __name__ == "__main__":
    main()
