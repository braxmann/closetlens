"""2D try-on: put garments on a photo of a person. The worker calculates the picture, see services/try_on.py."""
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import BeforeValidator
from sqlmodel import Session

from wardrobe.api.dependencies import find_garment, get_session, get_storage, models_enabled
from wardrobe.services import try_on
from wardrobe.storage.database import GarmentStatus, TryOnJob
from wardrobe.storage.files import FileStorage
from wardrobe.web.files import private_photo
from wardrobe.web.templating import templates

router = APIRouter()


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
    ids: GarmentIds = [],  # noqa: B006 - FastAPI copies it for every request
    portrait: UploadFile | None = None,
    shop_photo: UploadFile | None = None, region: Annotated[try_on.Region, Form()] = "tops",
    photo_type: Annotated[try_on.PhotoType, Form()] = "model",
    session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage),
):
    """Own garments (ids), a garment from the internet (shop_photo) or both on one person."""
    if not try_on_ready():
        raise HTTPException(503, "Die lokale Anprobe ist noch nicht eingerichtet.")
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "Ungültige Teileauswahl.")
    garments = [find_garment(key, session) for key in ids]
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
