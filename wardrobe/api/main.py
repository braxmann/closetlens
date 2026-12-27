import logging
import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Event, Thread
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select
from starlette.exceptions import HTTPException as StarletteHTTPException

from wardrobe.api.dependencies import get_engine, get_session, get_storage, models_enabled, storage
from wardrobe.images import UnreadableImage
from wardrobe.models.attribute_recognizer import AttributeRecognizer
from wardrobe.models.attributes import GarmentAttributes
from wardrobe.models.embedder import Embedder, OpenClipEmbedder
from wardrobe.models.zero_shot import ZeroShotAttributeRecognizer
from wardrobe.services.garments import correct_garment, create_garment
from wardrobe.storage.database import Garment
from wardrobe.storage.files import FileStorage
from wardrobe.web.pages import STATIC_DIR
from wardrobe.web.pages import router as pages_router
from wardrobe.web.pages import templates

logger = logging.getLogger(__name__)

# M6: Marqo with the last 2 blocks fine-tuned, the winner on the test set (see README).
# Created by scripts/finetune.py; data/ is not in git, so on a fresh machine the file has to be trained or copied first.
FINETUNED_CHECKPOINT = Path("data/models/finetune_marqo-last2-ls.pt")


def make_recognizer(embedder: Embedder) -> AttributeRecognizer:
    """The fine-tuned model if its checkpoint exists, otherwise zero-shot (no training needed, a bit less accurate).

    The brand stays empty in both cases: only the VLM could read it, and it is entered by hand in the detail view.
    """
    if FINETUNED_CHECKPOINT.exists():
        from wardrobe.models.finetuned import FinetunedAttributeRecognizer
        return FinetunedAttributeRecognizer(FINETUNED_CHECKPOINT, embedder)
    logger.warning("%s not found, falling back to zero-shot attribute recognition", FINETUNED_CHECKPOINT)
    return ZeroShotAttributeRecognizer(embedder)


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

    with Session(engine) as session:
        reset_stuck_garments(session)

    # Create objects (with brackets), not just name the classes. Loaded once for the whole server.
    remover = RembgBackgroundRemover("birefnet-general")
    # Fashion-specific, as accurate as SigLIP2 in M5 and three times faster.
    embedder = OpenClipEmbedder("hf-hub:Marqo/marqo-fashionSigLIP")
    # The recognizer shares the embedder: pattern and material come from zero-shot with the original Marqo.
    recognizer = make_recognizer(embedder)
    # The same object for the worker (images) and the search (texts): the model is loaded only once.
    app.state.embedder = embedder

    stop = Event()
    thread = Thread(target=run_worker, args=(engine, storage, remover, recognizer, embedder, stop), daemon=True)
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
app.include_router(pages_router)


@app.middleware("http")
async def only_own_forms(request: Request, call_next):
    """There is no login, so another website must not send forms to this server through the user's browser."""
    origin = request.headers.get("origin")  # browsers always add it to a form from somewhere else
    if request.method == "POST" and origin and urlsplit(origin).netloc != request.headers.get("host"):
        return JSONResponse({"detail": "Requests from other websites are not allowed"}, status_code=403)
    return await call_next(request)


@app.exception_handler(StarletteHTTPException)
async def show_error(request: Request, error: StarletteHTTPException):
    """A readable page for people, JSON for everybody else."""
    if "text/html" not in request.headers.get("accept", ""):
        return await http_exception_handler(request, error)
    message = error.detail if isinstance(error.detail, str) else "Diese Angaben kann ich nicht speichern."
    return templates.TemplateResponse(request, "error.html", {"message": message}, status_code=error.status_code)


@app.exception_handler(UnreadableImage)
async def show_unreadable_image(request: Request, error: UnreadableImage):
    return await show_error(request, HTTPException(422, "Dieses Bild kann ich nicht lesen. Nimm ein JPEG oder PNG."))


@app.get("/garments")
def list_garments(session: Session = Depends(get_session)) -> list[Garment]:
    return session.exec(select(Garment)).all()


@app.get("/garments/{garment_id}")
def get_garment(garment_id: int, session: Session = Depends(get_session)) -> Garment:
    garment = session.get(Garment, garment_id)
    if garment is None:
        raise HTTPException(status_code=404, detail="Garment not found")
    return garment

@app.post("/garments")
def upload_garment(
    photo: UploadFile,
    session: Session = Depends(get_session),
    storage: FileStorage = Depends(get_storage),
) -> Garment:
    return create_garment(session, storage, photo.file.read())

@app.patch("/garments/{garment_id}")
def patch_garment(
    garment_id: int,
    correction: GarmentAttributes,
    session: Session = Depends(get_session),
) -> Garment:
    garment = session.get(Garment, garment_id)
    if garment is None:
        raise HTTPException(status_code=404, detail="Garment not found")
    return correct_garment(session, garment, correction)
