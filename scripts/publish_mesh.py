"""Publish a reviewed local drape and corresponding reference body for the offline viewer."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh


def vertex_color(srgb):
    """An opaque color for glTF: vertex colors are linear there, while photos store sRGB values."""
    value = np.asarray(srgb, dtype=float)[:3] / 255
    linear = np.where(value <= 0.04045, value / 12.92, ((value + 0.055) / 1.055) ** 2.4)
    return np.append((linear * 255).round(), 255).astype("uint8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body", required=True, type=Path, help="GarmentCode body OBJ in metres")
    parser.add_argument("--drape", required=True, type=Path, help="Simulated garment GLB in metres")
    parser.add_argument("--id", required=True, type=int, help="Wardrobe garment id")
    parser.add_argument("--cutout", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/fitting"))
    args = parser.parse_args()
    mesh = trimesh.load(args.drape, force="mesh", process=False)
    with Image.open(args.cutout) as image:
        rgba = image.convert("RGBA")
        rgba.thumbnail((256, 256))
        pixels = np.asarray(rgba)
    foreground = pixels[pixels[..., 3] > 127]
    if not len(foreground):
        parser.error("Empty cutout")
    mesh.visual = trimesh.visual.ColorVisuals(mesh=mesh, face_colors=vertex_color(np.median(foreground, axis=0)))
    body = trimesh.load(args.body, force="mesh", process=False)
    body.apply_translation([0, max(0, -body.bounds[0, 1]), 0])
    body.visual = trimesh.visual.ColorVisuals(mesh=body, face_colors=vertex_color([198, 185, 171]))
    args.output.mkdir(parents=True, exist_ok=True)
    # Mixing garments draped on different bodies produces misleading fit.
    body_file = args.output / "body.glb"
    exported = body.export(file_type="glb")
    if body_file.exists() and body_file.read_bytes() != exported:
        parser.error("Target folder already contains a different body")
    if not body_file.exists():
        body_file.write_bytes(exported)
    target = args.output / f"{args.id}.glb"
    temp = target.with_suffix(".tmp")
    temp.write_bytes(mesh.export(file_type="glb"))
    temp.replace(target)


if __name__ == "__main__":
    main()
