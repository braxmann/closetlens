"""HTML pages for the browser. The JSON API stays in api/main.py.

The pages use htmx: HTML attributes like hx-post or hx-get send a request and swap the returned
HTML fragment into the page, so the server stays the only place with logic and we need almost no JavaScript.
"""
from datetime import date
from pathlib import Path
from typing import Annotated, get_args

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BeforeValidator, ValidationError
from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session, func, select

from wardrobe.api.dependencies import get_embedder, get_session, get_storage, models_enabled
from wardrobe.models.attributes import Category, Color, Formality, GarmentAttributes, Material, Pattern
from wardrobe.models.embedder import Embedder
from wardrobe.services.garments import correct_garment, create_garment, search_garments, similar_garments
from wardrobe.services import try_on
from wardrobe.services.outfits import Season, current_season, suggestions
from wardrobe.storage.database import Garment, GarmentStatus, TryOnJob, Wear
from wardrobe.storage.files import FileStorage

# Paths relative to this file, so the server finds them no matter where it is started from.
WEB_DIR = Path(__file__).parent
STATIC_DIR = WEB_DIR / "static"

# The allowed values come straight from the schema, so the form can never offer a value the schema rejects.
OPTIONS = {
    "category": get_args(Category),
    "main_color": get_args(Color),
    "pattern": get_args(Pattern),
    "material": get_args(Material),
    "formality": get_args(Formality),
}

# Code and database stay English; only the screen shows German words.
LABELS = {
    "t-shirt": "T-Shirt", "shirt": "Hemd", "sweater": "Pullover", "jacket": "Jacke", "pants": "Hose",
    "shorts": "Shorts", "skirt": "Rock", "dress": "Kleid", "shoes": "Schuhe",
    "black": "Schwarz", "white": "Weiß", "gray": "Grau", "beige": "Beige", "brown": "Braun", "blue": "Blau",
    "green": "Grün", "red": "Rot", "yellow": "Gelb", "pink": "Rosa", "purple": "Lila", "multicolor": "Bunt",
    "solid": "Einfarbig", "striped": "Gestreift", "checked": "Kariert", "dotted": "Gepunktet", "graphic": "Print",
    "cotton": "Baumwolle", "denim": "Denim", "wool": "Wolle", "linen": "Leinen", "leather": "Leder",
    "synthetic": "Synthetik", "casual": "Lässig", "smart": "Schick", "formal": "Formell", "other": "Sonstiges",
    "pending": "Wartet", "processing": "In Arbeit", "done": "Fertig", "failed": "Fehler",
}

# German endings, as in "rotes Hemd", "beiges Kleid" or "Hosen". Short ones for words that already end in "e".
ENDINGS = ("", "e", "es", "er", "en", "em", "s", "r", "n", "m")

# A search always ranks every garment, even ones that fit badly, so only the best ones are shown.
SEARCH_RESULTS = 12
SIMILAR_RESULTS = 6
RECENT_TRY_ONS = 8

templates = Jinja2Templates(directory=WEB_DIR / "templates")
# Templates may only use the file name of a stored path: "data/cutouts/ab12.png" -> "ab12.png".
# Path().name also handles Windows paths with backslashes, which matters on the server PC.
templates.env.filters["filename"] = lambda path: Path(path).name
templates.env.filters["label"] = lambda value: LABELS.get(value, value)

# A router collects routes; main.py adds them to the app with include_router.
router = APIRouter()


def find_garment(session: Session, garment_id: int) -> Garment:
    garment = session.get(Garment, garment_id)
    if garment is None:
        raise HTTPException(status_code=404, detail="Garment not found")
    return garment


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
    return templates.TemplateResponse(
        request,
        "gallery.html",
        {"garments": garments, "model_search": embedder is not None, "options": OPTIONS, "category": category, "main_color": main_color, "q": q},
    )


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
def icon(request: Request, garment_id: int, session: Session = Depends(get_session)):
    # Polled by icons that are still being processed, until they are done or failed.
    garment = find_garment(session, garment_id)
    return templates.TemplateResponse(request, "_icon.html", {"garment": garment})


@router.get("/items/{garment_id}")
def edit_form(request: Request, garment_id: int, session: Session = Depends(get_session)):
    garment = find_garment(session, garment_id)
    similar = similar_garments(session, garment, k=SIMILAR_RESULTS)
    days = session.exec(select(Wear.day).where(Wear.garment_id == garment_id).order_by(Wear.day.desc())).all()
    return templates.TemplateResponse(
        request, "edit.html", {"garment": garment, "options": OPTIONS, "similar": similar, "days": days}
    )


@router.post("/items/{garment_id}")
def edit_save(
    garment_id: int,
    category: Annotated[str, Form()],
    main_color: Annotated[str, Form()],
    pattern: Annotated[str, Form()],
    brand: Annotated[str, Form()] = "",
    material: Annotated[str, Form()] = "",
    formality: Annotated[str, Form()] = "",
    session: Session = Depends(get_session),
):
    garment = find_garment(session, garment_id)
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


@router.get("/outfits")
def outfits(
    request: Request, season: Season | None = None,
    session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage),
):
    season = season or current_season(date.today())
    garments = session.exec(select(Garment).where(Garment.status == GarmentStatus.DONE).order_by(Garment.id)).all()
    return templates.TemplateResponse(request, "outfits.html", {
        "try_on_ready": try_on_ready(), "default_photo": default_photo(storage), "outfits": suggestions(garments, season), "season": season,
        "seasons": {"spring": "Frühling", "summer": "Sommer", "autumn": "Herbst", "winter": "Winter"},
    })


@router.post("/items/{garment_id}/wear")
def record_wear(garment_id: int, session: Session = Depends(get_session)):
    find_garment(session, garment_id)
    row = insert(Wear).values(garment_id=garment_id, day=date.today()).on_conflict_do_nothing()
    session.execute(row)
    session.commit()
    return RedirectResponse("/statistics", status_code=303)


@router.get("/statistics")
def statistics(request: Request, session: Session = Depends(get_session)):
    rows = session.exec(
        select(Garment.id, Garment.category, func.count(Wear.day), func.max(Wear.day))
        .outerjoin(Wear, Wear.garment_id == Garment.id)
        .group_by(Garment.id).order_by(func.count(Wear.day), Garment.id)
    ).all()
    return templates.TemplateResponse(request, "statistics.html", {"rows": rows})


def try_on_ready() -> bool:
    return models_enabled() and try_on.is_installed()


def default_photo(storage: FileStorage) -> Path | None:
    """Who wears the clothes if no photo is sent along: the user, otherwise the demo person of FASHN."""
    return next((path for path in (storage.person_photo, try_on.EXAMPLE) if path.is_file()), None)


def chosen(upload: UploadFile | None) -> UploadFile | None:
    """Browsers send an empty file field as an upload without a file name."""
    return upload if upload is not None and upload.filename else None


# The option "Nichts" in a select arrives as an empty text.
GarmentIds = Annotated[list[int], BeforeValidator(lambda values: [value for value in values if value != ""]), Form(max_length=4)]


@router.post("/try-on")
def start_try_on(
    ids: GarmentIds = [], portrait: UploadFile | None = None,
    shop_photo: UploadFile | None = None, region: Annotated[try_on.Region, Form()] = "tops",
    photo_type: Annotated[try_on.PhotoType, Form()] = "model",
    session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage),
):
    """Own garments (ids), a garment from the internet (shop_photo) or both on one person."""
    if not try_on_ready():
        raise HTTPException(503, "Die lokale Anprobe ist noch nicht eingerichtet.")
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "Ungültige Teileauswahl.")
    garments = [find_garment(session, key) for key in ids]
    portrait, shop_photo = chosen(portrait), chosen(shop_photo)
    person = portrait.file if portrait else default_photo(storage)
    if person is None:
        raise HTTPException(422, "Bitte ein Personenfoto auswählen.")
    shop = try_on.ShopPhoto(shop_photo.file, region, photo_type) if shop_photo else None
    try:
        job = try_on.queue_try_on(session, storage, garments, person, shop)
    except try_on.NothingToWear as exc:
        raise HTTPException(422, "Diese Teile lassen sich nicht anprobieren, oder ihr freigestelltes Bild fehlt noch.") from exc
    return RedirectResponse(f"/try-on/{job.id}", status_code=303)


def find_job(job_id: str, session: Session = Depends(get_session)) -> TryOnJob:
    job = session.get(TryOnJob, job_id)
    if job is None:
        raise HTTPException(404, "Diese Anprobe gibt es nicht mehr.")
    return job


@router.get("/try-on/{job_id}")
def try_on_status(request: Request, job: TryOnJob = Depends(find_job)):
    return templates.TemplateResponse(request, "try_on.html", {"job": job})


@router.get("/try-on/{job_id}/result")
def try_on_image(job: TryOnJob = Depends(find_job), storage: FileStorage = Depends(get_storage)):
    return private_photo(storage.base_dir / "try_on" / job.id / "result.png", "image/png")


@router.post("/try-on/{job_id}/delete")
def delete_try_on(
    job: TryOnJob = Depends(find_job), session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage),
):
    if job.status == GarmentStatus.PROCESSING:
        raise HTTPException(409, "Diese Anprobe wird gerade berechnet. Warte, bis sie fertig ist.")
    try_on.delete_try_on(session, storage, job)
    return RedirectResponse("/twin", status_code=303)


@router.get("/twin")
def twin(request: Request, session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage)):
    garments = session.exec(select(Garment).where(Garment.status == GarmentStatus.DONE).order_by(Garment.id)).all()
    return templates.TemplateResponse(request, "twin.html", {
        "model": storage.twin_model.is_file(), "photo": storage.person_photo.is_file(), "try_on_ready": try_on_ready(),
        "default_photo": default_photo(storage),
        "try_ons": session.exec(select(TryOnJob).order_by(TryOnJob.created_at.desc()).limit(RECENT_TRY_ONS)).all(),
        "wearable": [g for g in garments if g.cutout_path and try_on.CATEGORIES.get(g.category) in ("tops", "bottoms")],
    })


@router.get("/twin/model")
def twin_model(storage: FileStorage = Depends(get_storage)):
    return existing_file(storage.twin_model, "application/json")


@router.get("/twin/photo")
def twin_photo(storage: FileStorage = Depends(get_storage)):
    return private_photo(storage.person_photo, "image/jpeg")


@router.post("/twin/photo")
def save_twin_photo(photo: UploadFile, storage: FileStorage = Depends(get_storage)):
    try_on.save_photo(photo.file, storage.person_photo)
    return RedirectResponse("/twin", status_code=303)


@router.post("/twin/photo/delete")
def delete_twin_photo(storage: FileStorage = Depends(get_storage)):
    storage.person_photo.unlink(missing_ok=True)
    return RedirectResponse("/twin", status_code=303)


@router.get("/fitting")
def fitting(request: Request, session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage)):
    folder = storage.base_dir / "fitting"
    garments = session.exec(select(Garment).where(Garment.status == GarmentStatus.DONE).order_by(Garment.id)).all()
    available = [g for g in garments if (folder / f"{g.id}.glb").is_file()]
    return templates.TemplateResponse(request, "fitting.html", {
        "body": (folder / "body.glb").is_file(), "description": "Vorschau auf dem Referenzkörper",
        "tops": [g for g in available if try_on.CATEGORIES.get(g.category) == "tops"],
        "bottoms": [g for g in available if try_on.CATEGORIES.get(g.category) == "bottoms"],
        "dresses": [g for g in available if try_on.CATEGORIES.get(g.category) == "one-pieces"],
    })


@router.get("/fitting/body")
def fitting_body(storage: FileStorage = Depends(get_storage)):
    return existing_file(storage.base_dir / "fitting/body.glb", "model/gltf-binary")


@router.get("/fitting/mesh/{garment_id}")
def fitting_mesh(garment_id: int, storage: FileStorage = Depends(get_storage)):
    return existing_file(storage.base_dir / "fitting" / f"{garment_id}.glb", "model/gltf-binary")


def existing_file(path: Path, media_type: str) -> FileResponse:
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type=media_type)


def private_photo(path: Path, media_type: str) -> FileResponse:
    response = existing_file(path, media_type)
    response.headers["Cache-Control"] = "no-store"  # a deleted photo must not survive in the browser
    return response
