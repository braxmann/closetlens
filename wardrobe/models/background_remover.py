from functools import partial
from typing import Protocol

import onnxruntime as ort
from PIL import Image
from rembg import new_session, remove


class BackgroundRemover(Protocol):
    def rem_background(self, image: Image.Image) -> Image.Image:
        ...


class RembgBackgroundRemover:
    def __init__(self, model: str):
        self.model = model
        self.session = self.load()

    def load(self):
        # Finds the CUDA DLLs that come with PyTorch. Without it, onnxruntime silently falls back to the CPU on Windows.
        ort.preload_dlls()
        # BiRefNet needs almost 7 GB for a moment. The memory pattern would reserve it a second time, too much for 8 GB.
        options = ort.SessionOptions()
        options.enable_mem_pattern = False
        session = new_session(self.model, sess_opts=options)
        inner = session.inner_session
        if "CUDAExecutionProvider" in inner.get_providers():
            # Give the memory back after every picture, because the try-on needs the card too. rembg has no option for it.
            release = ort.RunOptions()
            release.add_run_config_entry("memory.enable_memory_arena_shrinkage", "gpu:0")
            inner.run = partial(inner.run, run_options=release)
        return session

    def leave_card(self) -> None:
        # A session cannot move to the CPU, so it is dropped and loaded again for the next photo.
        if self.session and "CUDAExecutionProvider" in self.session.inner_session.get_providers():
            self.session = None

    def return_to_card(self) -> None:
        pass  # rem_background does it, because loading takes seconds and the next job may be another try-on

    def rem_background(self, image: Image.Image) -> Image.Image:
        if self.session is None:
            self.session = self.load()
        # Pass the loaded session. Without it, rembg loads its own default model on every call.
        return remove(image, session=self.session)
