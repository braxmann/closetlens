"""The web server: starts the worker and puts API and pages together. Start with: uvicorn wardrobe.api.main:app"""
import mimetypes
from contextlib import asynccontextmanager
from functools import partial
from http import HTTPStatus
from threading import Event, Thread

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from wardrobe.api import garments
from wardrobe.api.dependencies import get_engine, models_enabled, storage
from wardrobe.api.protection import reason_to_refuse
from wardrobe.images import UnreadableImage
from wardrobe.web import pages
from wardrobe.web.templating import STATIC_DIR, templates


@asynccontextmanager
async def lifespan(app: FastAPI):
    # get_session is meant for FastAPI's Depends; here we open a session ourselves.
    engine = get_engine()
    if not models_enabled():
        app.state.embedder = None
        yield
        return

    from wardrobe.jobs.worker import reset_stuck_garments, run_worker
    from wardrobe.models.background_remover import RembgBackgroundRemover
    from wardrobe.models.embedder import MARQO, OpenClipEmbedder
    from wardrobe.models.graphics_card import freed_card
    from wardrobe.models.recognizers import best_local_recognizer

    with Session(engine) as session:
        reset_stuck_garments(session)

    # Create objects (with brackets), not just name the classes. Loaded once for the whole server.
    remover = RembgBackgroundRemover("birefnet-general")
    # Fashion-specific, as accurate as SigLIP2 in M5 and three times faster.
    embedder = OpenClipEmbedder(MARQO)
    # The recognizer shares the embedder: pattern and material come from zero-shot with the original Marqo.
    recognizer = best_local_recognizer(embedder)
    # The same object for the worker (images) and the search (texts): the model is loaded only once.
    app.state.embedder = embedder

    stop = Event()
    # The zero-shot recognizer has no model of its own, it only uses the embedder.
    card_users = [model for model in (remover, embedder, recognizer) if hasattr(model, "leave_card")]
    free_card = partial(freed_card, *card_users)
    thread = Thread(target=run_worker, args=(engine, storage, remover, recognizer, embedder, stop, free_card), daemon=True)
    thread.start()

    try:
        yield
    finally:
        stop.set()
        thread.join()
        app.state.embedder = None


app = FastAPI(lifespan=lifespan)

# Windows takes file types from its registry, where .js is often "text/plain". Browsers then refuse to run modules.
mimetypes.add_type("text/javascript", ".js")

# Make folders reachable by URL: /static/... for CSS and JS, /cutouts/... for the cut-out photos.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
# check_dir=False: on a fresh install the folder only appears with the first processed photo.
app.mount("/cutouts", StaticFiles(directory=storage.base_dir / "cutouts", check_dir=False), name="cutouts")
app.mount("/thumbnails", StaticFiles(directory=storage.base_dir / "thumbnails", check_dir=False), name="thumbnails")
app.include_router(garments.router)
app.include_router(pages.router)


@app.middleware("http")
async def keep_other_websites_out(request: Request, call_next):
    reason = reason_to_refuse(request)
    return await show_error(request, HTTPException(403, reason)) if reason else await call_next(request)


@app.exception_handler(StarletteHTTPException)
async def show_error(request: Request, error: StarletteHTTPException):
    """A readable page for people, JSON for everybody else."""
    if "text/html" not in request.headers.get("accept", ""):
        return await http_exception_handler(request, error)
    message = error.detail if isinstance(error.detail, str) else "Diese Angaben kann ich nicht speichern."
    if message == HTTPStatus(error.status_code).phrase:  # the English default of an error without its own text
        message = "Diese Seite gibt es nicht." if error.status_code == 404 else "Das hat nicht geklappt."
    return templates.TemplateResponse(request, "error.html", {"message": message}, status_code=error.status_code)


@app.exception_handler(UnreadableImage)
async def show_unreadable_image(request: Request, error: UnreadableImage):
    return await show_error(request, HTTPException(422, "Dieses Bild kann ich nicht lesen. Nimm ein JPEG oder PNG."))
