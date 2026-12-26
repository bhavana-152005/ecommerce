"""What the owner can change without touching code: the theme, the opening words and the contact email.

Each value is one row in the settings table. A value that was never changed, or was reset,
has no row and uses the default here. Pages are filled in on the server, so a visitor
never sees the old theme flash past first.
"""
import hashlib
import re
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete
from sqlalchemy.orm import Session

from .db import Setting

STATIC = Path(__file__).parent / "static"
# Name, then the colours shown on the button: background, page and accent.
THEMES = {"aubergine": ("Aubergine and gold", "#3e2557", "#2a173d"),
          "emerald": ("Emerald and gold", "#1a4538", "#12332a"),
          "midnight": ("Midnight and gold", "#24365f", "#17233f"),
          "bordeaux": ("Bordeaux and gold", "#5c1f33", "#3e1422"),
          "noir": ("Noir and gold", "#2b2829", "#1a1819")}
DEFAULTS = {"theme": "aubergine",
            "headline": "Where luxury meets minimalism",
            "tagline": "Indian artistry in modern Western couture.",
            "contact_email": "bhvngadde15@gmail.com",
            "contact_title": "Looking to develop this idea?",
            "contact_text": "For more queries, connect with us at"}


class Site(BaseModel):
    theme: Literal[tuple(THEMES)]
    headline: str = Field(min_length=3, max_length=48)
    tagline: str = Field(min_length=3, max_length=90)
    contact_email: str = Field(max_length=254)
    contact_title: str = Field(min_length=3, max_length=60)
    contact_text: str = Field(min_length=3, max_length=140)

    @field_validator("*", mode="before")
    @classmethod
    def tidy(cls, value):
        return " ".join(value.split()) if isinstance(value, str) else value

    @field_validator("contact_email")
    @classmethod
    def is_email(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+", value):
            raise ValueError("That does not look like an email address.")
        return value


def read(db: Session) -> dict:
    rows = {name: db.get(Setting, name) for name in DEFAULTS}
    values = {name: rows[name].value if rows[name] else default for name, default in DEFAULTS.items()}
    return values if values["theme"] in THEMES else {**values, "theme": DEFAULTS["theme"]}


def write(db: Session, site: Site) -> dict:
    for name, value in site.model_dump().items():
        if value == DEFAULTS[name]:
            db.execute(delete(Setting).where(Setting.name == name))
        else:
            db.merge(Setting(name=name, value=value))
    db.commit()
    return read(db)


@lru_cache
def _page(name: str) -> str:
    """Scripts and styles get a mark of their contents, so a returning visitor never runs an old one with a new page."""
    def marked(found):
        return f"{found[0]}?v={hashlib.sha256((STATIC / found[1]).read_bytes()).hexdigest()[:10]}"
    return re.sub(r"/static/([\w-]+\.(?:js|css))", marked, (STATIC / name).read_text(encoding="utf-8"))


def render(name: str, db: Session) -> str:
    """The page with the owner's settings in place of its {{names}}."""
    values = {**read(db)}
    values["page_colour"] = THEMES[values["theme"]][2]
    return re.sub(r"\{\{(\w+)\}\}", lambda m: escape(values[m[1]]), _page(name))
