"""The JSON API of the wardrobe, for scripts and other programs. The browser uses the pages in web/pages/."""
from fastapi import APIRouter, Depends, UploadFile
from sqlmodel import Session, select

from wardrobe.api.dependencies import find_garment, get_session, get_storage
from wardrobe.models.attributes import GarmentAttributes
from wardrobe.services.garments import correct_garment, create_garment
from wardrobe.storage.database import Garment
from wardrobe.storage.files import FileStorage

router = APIRouter(prefix="/garments")


@router.get("")
def list_garments(session: Session = Depends(get_session)) -> list[Garment]:
    return session.exec(select(Garment)).all()


@router.get("/{garment_id}")
def get_garment(garment: Garment = Depends(find_garment)) -> Garment:
    return garment


@router.post("")
def upload_garment(
    photo: UploadFile, session: Session = Depends(get_session), storage: FileStorage = Depends(get_storage),
) -> Garment:
    return create_garment(session, storage, photo.file.read())


@router.patch("/{garment_id}")
def patch_garment(
    correction: GarmentAttributes, garment: Garment = Depends(find_garment), session: Session = Depends(get_session),
) -> Garment:
    return correct_garment(session, garment, correction)
