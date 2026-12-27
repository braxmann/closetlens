"""The wardrobe: gallery with search and upload, and the page to correct one garment."""
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlmodel import Session, func, select

from wardrobe.api.dependencies import find_garment, get_embedder, get_session, get_storage
from wardrobe.models.attributes import GarmentAttributes
from wardrobe.models.embedder import Embedder
from wardrobe.services.garments import correct_garment, create_garment, search_garments, similar_garments
from wardrobe.storage.database import Garment, Wear
from wardrobe.storage.files import FileStorage
from wardrobe.web.templating import LABELS, OPTIONS, templates

# German endings, as in "rotes Hemd", "beiges Kleid" or "Hosen". Short ones for words that already end in "e".
ENDINGS = ("", "e", "es", "er", "en", "em", "s", "r", "n", "m")

# A search always ranks every garment, even ones that fit badly, so only the best ones are shown.
SEARCH_RESULTS = 12
SIMILAR_RESULTS = 6

router = APIRouter()


def matches_word(garment: Garment, word: str) -> bool:
    """Whether one search word names an attribute, in English or German. The word must be in casefold form."""
    stems = {word.removesuffix(ending) for ending in ENDINGS}  # "rotes" also finds "Rot"
    for value in (garment.category, garment.main_color, garment.pattern, garment.material, garment.brand):
        for name in (value, LABELS.get(value)) if value else ():
            if name and (word in name.casefold() or name.casefold() in stems):
                return True
    return False


@router.get("/")
def gallery(
    request: Request,
    session: Session = Depends(get_session),
    category: str | None = None,
    main_color: str | None = None,
    q: str | None = None,
    embedder: Embedder | None = Depends(get_embedder),
):
    q = (q or "").strip()
    # Newest first, so a fresh upload appears at the top. Empty filter values ("") mean "all".
    query = select(Garment).order_by(Garment.created_at.desc())
    if category:
        query = query.where(Garment.category == category)
    if main_color:
        query = query.where(Garment.main_color == main_color)
    garments = session.exec(query).all()
    if q and embedder is not None:
        # Text search: best match first instead of newest first. The filters still apply, and garments
        # without an embedding (not processed yet) cannot be found.
        allowed = {garment.id for garment in garments}
        ranked = search_garments(session, embedder, q, k=None)
        garments = [garment for garment in ranked if garment.id in allowed][:SEARCH_RESULTS]
    elif q:
        words = q.casefold().split()
        garments = [garment for garment in garments if all(matches_word(garment, word) for word in words)]
    # The dict holds the variables the template can use.
    return templates.TemplateResponse(request, "gallery.html", {
        "garments": garments, "model_search": embedder is not None, "options": OPTIONS,
        "category": category, "main_color": main_color, "q": q,
    })


@router.post("/upload")
def upload(
    request: Request,
    photo: UploadFile,
    session: Session = Depends(get_session),
    storage: FileStorage = Depends(get_storage),
):
    garment = create_garment(session, storage, photo.file.read())
    total = session.exec(select(func.count()).select_from(Garment)).one()
    # Only the new icon goes back; htmx puts it at the start of the icon grid.
    return templates.TemplateResponse(request, "upload_result.html", {"garment": garment, "total": total})


@router.get("/items/{garment_id}/icon")
def icon(request: Request, garment: Garment = Depends(find_garment)):
    # Polled by icons that are still being processed, until they are done or failed.
    return templates.TemplateResponse(request, "_icon.html", {"garment": garment})


@router.get("/items/{garment_id}")
def edit_form(request: Request, garment: Garment = Depends(find_garment), session: Session = Depends(get_session)):
    similar = similar_garments(session, garment, k=SIMILAR_RESULTS)
    days = session.exec(select(Wear.day).where(Wear.garment_id == garment.id).order_by(Wear.day.desc())).all()
    return templates.TemplateResponse(
        request, "edit.html", {"garment": garment, "options": OPTIONS, "similar": similar, "days": days}
    )


@router.post("/items/{garment_id}")
def edit_save(
    category: Annotated[str, Form()],
    main_color: Annotated[str, Form()],
    pattern: Annotated[str, Form()],
    brand: Annotated[str, Form()] = "",
    material: Annotated[str, Form()] = "",
    formality: Annotated[str, Form()] = "",
    garment: Garment = Depends(find_garment),
    session: Session = Depends(get_session),
):
    try:
        # An empty select option means "unknown", which is None in the schema.
        correction = GarmentAttributes(
            category=category,
            main_color=main_color,
            pattern=pattern,
            brand=brand,
            material=material or None,
            formality=formality or None,
        )
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=error.errors()) from error
    correct_garment(session, garment, correction)
    # 303 tells the browser to load the gallery with GET, so a reload does not send the form again.
    return RedirectResponse("/", status_code=303)
