"""3D try-on: shows simulated garments that were registered with scripts/app/publish_mesh.py."""
from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from wardrobe.api.dependencies import get_session, get_storage
from wardrobe.services.garments import finished_garments
from wardrobe.services.try_on import CATEGORIES
from wardrobe.storage.database import Garment
from wardrobe.storage.files import FileStorage
from wardrobe.web.files import existing_file
from wardrobe.web.templating import templates

router = APIRouter()


@router.get("/fitting")
def fitting(request: Request, session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage)):
    folder = storage.base_dir / "fitting"
    available = [garment for garment in finished_garments(session) if (folder / f"{garment.id}.glb").is_file()]

    def shown_as(region: str) -> list[Garment]:
        return [garment for garment in available if CATEGORIES.get(garment.category) == region]

    return templates.TemplateResponse(request, "fitting.html", {
        "body": (folder / "body.glb").is_file(), "description": "Vorschau auf dem Referenzkörper",
        "tops": shown_as("tops"), "bottoms": shown_as("bottoms"), "dresses": shown_as("one-pieces"),
    })


@router.get("/fitting/body")
def fitting_body(storage: FileStorage = Depends(get_storage)):
    return existing_file(storage.base_dir / "fitting/body.glb", "model/gltf-binary")


@router.get("/fitting/mesh/{garment_id}")
def fitting_mesh(garment_id: int, storage: FileStorage = Depends(get_storage)):
    return existing_file(storage.base_dir / "fitting" / f"{garment_id}.glb", "model/gltf-binary")
