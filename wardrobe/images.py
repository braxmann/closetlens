"""Small helpers for pictures. Only needs Pillow, because the try-on renderer uses it in its own environment too."""
from pathlib import Path
from typing import BinaryIO

from PIL import Image, ImageOps


class UnreadableImage(ValueError):
    """The file is no picture, is damaged or is far too large."""


def open_upright(source: BinaryIO | Path) -> Image.Image:
    """Read a whole picture. Phones store "rotate this" as a note in the file, which is applied to the pixels here."""
    try:
        with Image.open(source) as image:
            return ImageOps.exif_transpose(image)
    # SyntaxError is what Pillow raises for some damaged PNG files.
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise UnreadableImage(str(error)) from error


def on_white(image: Image.Image) -> Image.Image:
    """RGB without transparency. A plain convert("RGB") would show whatever color hides behind transparent pixels."""
    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, "white")
    background.alpha_composite(rgba)
    return background.convert("RGB")
