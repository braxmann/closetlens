"""My twin: the 3D body, the own photo and the latest try-ons. The body itself is calculated in static/twin/."""
from fastapi import APIRouter, Depends, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from wardrobe.api.dependencies import get_session, get_storage
from wardrobe.services import try_on
from wardrobe.services.garments import finished_garments
from wardrobe.storage.files import FileStorage
from wardrobe.web.files import existing_file, private_photo
from wardrobe.web.pages.try_on import default_photo, try_on_ready
from wardrobe.web.templating import templates

RECENT_TRY_ONS = 8

router = APIRouter()


@router.get("/twin")
def twin(request: Request, session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage)):
    return templates.TemplateResponse(request, "twin.html", {
        "model": storage.twin_model.is_file(), "photo": storage.person_photo.is_file(),
        "try_on_ready": try_on_ready(), "default_photo": default_photo(storage),
        "try_ons": try_on.recent_try_ons(session, RECENT_TRY_ONS),
        "wearable": [
            garment for garment in finished_garments(session)
            if garment.cutout_path and try_on.CATEGORIES.get(garment.category) in ("tops", "bottoms")
        ],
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
