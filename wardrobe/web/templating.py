"""Templates and the German words they show. Used by every page."""
from pathlib import Path
from typing import get_args

from fastapi.templating import Jinja2Templates

from wardrobe.models.attributes import Category, Color, Formality, Material, Pattern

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

templates = Jinja2Templates(directory=WEB_DIR / "templates")
# Templates may only use the file name of a stored path: "data/cutouts/ab12.png" -> "ab12.png".
# Path().name also handles Windows paths with backslashes, which matters on the server PC.
templates.env.filters["filename"] = lambda path: Path(path).name
templates.env.filters["label"] = lambda value: LABELS.get(value, value)
