"""HTML pages for the browser, one file per area. The JSON API is in api/garments.py.

The pages use htmx: HTML attributes like hx-post or hx-get send a request and swap the returned
HTML fragment into the page, so the server stays the only place with logic and we need almost no JavaScript.
"""
from fastapi import APIRouter

from wardrobe.web.pages import fitting, gallery, outfits, try_on, twin

# A router collects routes; main.py adds them to the app with include_router.
router = APIRouter()
for area in (gallery, outfits, try_on, twin, fitting):
    router.include_router(area.router)
