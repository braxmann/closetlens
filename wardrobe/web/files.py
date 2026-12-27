"""Files that are sent to the browser, but not from a public folder."""
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse


def existing_file(path: Path, media_type: str) -> FileResponse:
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type=media_type)


def private_photo(path: Path, media_type: str) -> FileResponse:
    response = existing_file(path, media_type)
    response.headers["Cache-Control"] = "no-store"  # a deleted photo must not survive in the browser
    return response
