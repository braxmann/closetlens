from typing import Protocol

from PIL import Image
from rembg import new_session, remove


class BackgroundRemover(Protocol):
    def rem_background(self, image: Image.Image) -> Image.Image:
        ...


class RembgBackgroundRemover:
    def __init__(self, model: str):
        self.session = new_session(model)

    def rem_background(self, image: Image.Image) -> Image.Image:
        # Pass the session loaded in __init__. Without it, rembg loads its own default model on every call.
        return remove(image, session=self.session)
