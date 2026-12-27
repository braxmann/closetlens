"""Outfit suggestions and the record of what was worn when."""
from datetime import date

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session, func, select

from wardrobe.api.dependencies import find_garment, get_session, get_storage
from wardrobe.services.garments import finished_garments
from wardrobe.services.outfits import Season, current_season, suggestions
from wardrobe.storage.database import Garment, Wear
from wardrobe.storage.files import FileStorage
from wardrobe.web.pages.try_on import default_photo, try_on_ready
from wardrobe.web.templating import templates

SEASONS = {"spring": "Frühling", "summer": "Sommer", "autumn": "Herbst", "winter": "Winter"}

router = APIRouter()


@router.get("/outfits")
def outfits(
    request: Request, season: Season | None = None,
    session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage),
):
    season = season or current_season(date.today())
    return templates.TemplateResponse(request, "outfits.html", {
        "outfits": suggestions(finished_garments(session), season), "season": season, "seasons": SEASONS,
        "try_on_ready": try_on_ready(), "default_photo": default_photo(storage),
    })


@router.post("/items/{garment_id}/wear")
def record_wear(garment: Garment = Depends(find_garment), session: Session = Depends(get_session)):
    row = insert(Wear).values(garment_id=garment.id, day=date.today()).on_conflict_do_nothing()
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
