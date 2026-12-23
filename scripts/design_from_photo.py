"""Generate a GarmentCode design preset from a cutout and optional garment measurements."""
import argparse
from io import BytesIO
from pathlib import Path
from typing import Literal

from ollama import Client
from PIL import Image
from pydantic import BaseModel
import yaml


class Style(BaseModel):
    category: Literal["top", "pants", "unsupported"]
    neckline: Literal["round", "v-neck", "square", "unknown"]
    sleeves: Literal["none", "short", "long", "unknown"]


def apply_style(design, style):
    meta = design["meta"]
    if style.category == "unsupported":
        raise ValueError("This garment needs a different pattern program")
    if style.category == "pants":
        meta["upper"]["v"] = None
        meta["bottom"]["v"] = "Pants"
        meta["wb"]["v"] = "StraightWB"
        return
    meta["upper"]["v"], meta["bottom"]["v"], meta["wb"]["v"] = "Shirt", None, None
    necklines = {"round": "CircleNeckHalf", "v-neck": "VNeckHalf", "square": "SquareNeckHalf"}
    if style.neckline in necklines:
        design["collar"]["f_collar"]["v"] = necklines[style.neckline]
    if style.sleeves != "unknown":
        design["sleeve"]["sleeveless"]["v"] = style.sleeves == "none"
        if style.sleeves in {"short", "long"}:
            design["sleeve"]["length"]["v"] = 0.3 if style.sleeves == "short" else 0.95


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cutout", type=Path)
    parser.add_argument("--preset", type=Path, required=True, help="Original t-shirt.yaml design preset")
    parser.add_argument("--body", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--model", default="qwen2.5vl:3b")
    parser.add_argument("--flat-chest-cm", type=float, help="Flat garment width at the chest")
    parser.add_argument("--side-length-cm", type=float, help="Target bodice length before shoulder shaping")
    args = parser.parse_args()
    with Image.open(args.cutout) as image:
        rgba = image.convert("RGBA")
        rgba.thumbnail((768, 768))
        rgb = Image.new("RGB", rgba.size, "white")
        rgb.paste(rgba, mask=rgba.getchannel("A"))
        buffer = BytesIO()
        rgb.save(buffer, "JPEG")
    reply = Client(host="http://127.0.0.1:11434").chat(model=args.model, format=Style.model_json_schema(),
        messages=[{"role": "user", "content": "Identify only visible garment type, front neckline and sleeves. "
                   "Use unknown for hidden details. Dresses and outerwear are unsupported.",
                   "images": [buffer.getvalue()]}], options={"temperature": 0}, keep_alive=0)
    style = Style.model_validate_json(reply.message.content)
    preset = yaml.safe_load(args.preset.read_text())
    design = preset["design"]
    apply_style(design, style)
    body = yaml.safe_load(args.body.read_text())["body"]
    for field, measured, reference, factor in [
        ("width", args.flat_chest_cm, "bust", 2), ("length", args.side_length_cm, "waist_line", 1),
    ]:
        if measured is None:
            continue
        if style.category != "top" or measured <= 0 or not body.get(reference):
            parser.error(f"Cannot use {field} without positive shirt and body measurements")
        design["shirt"][field]["v"] = factor * measured / body[reference]
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(yaml.safe_dump(preset, sort_keys=False))


if __name__ == "__main__":
    main()
