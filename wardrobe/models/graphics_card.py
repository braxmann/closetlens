"""Share one graphics card between the models of the app and the try-on, which needs almost all of its 8 GB."""
import gc
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

import torch
from torch import nn

logger = logging.getLogger(__name__)


class CardUser(Protocol):
    def leave_card(self) -> None:
        ...

    def return_to_card(self) -> None:
        ...


def move_to_card(model: nn.Module) -> str:
    """Returns the device the model is on afterwards: a full card must not stop the app, only slow it down."""
    try:
        model.to("cuda")
        return "cuda"
    except torch.OutOfMemoryError:
        logger.warning("The graphics card is full, %s stays on the CPU", type(model).__name__)
        model.to("cpu")
        return "cpu"


@contextmanager
def freed_card(*models: CardUser) -> Iterator[None]:
    """The models leave the card for the time of the with block."""
    if not torch.cuda.is_available():
        yield
        return
    try:
        for model in models:
            model.leave_card()
        gc.collect()  # the session of the background remover refers to itself, so only this really frees it
        torch.cuda.empty_cache()
        yield
    finally:
        for model in models:
            model.return_to_card()
