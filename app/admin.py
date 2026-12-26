"""The owner's portal: sales, inventory, photos, orders and settings.

It has its own password and its own cookie, separate from customer accounts. The first
password is ADMIN_PASSWORD (at least 12 characters); without that variable the portal is closed.
The owner can then choose their own in Settings, and ADMIN_PASSWORD stops working. If they
forget it, giving ADMIN_PASSWORD a new value clears their own and lets them back in.
"""
import hashlib
import hmac
import os
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import timedelta, timezone
from functools import lru_cache
from typing import Literal

import cv2
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from . import settings
from .catalogue import PRODUCTS
from .db import BagItem, Order, OrderItem, Photo, Product, SessionLocal, Setting, User, now
from .stylist import CATEGORIES, COLOURS, OCCASIONS

COOKIE = "bellevoix_admin"
HOURS, STAY = 8, 30 * 24  # how long a sign-in lasts, and with "keep me signed in"
MAX_UPLOAD = 10 * 1024 * 1024
LOW = 3
INDIA = timezone(timedelta(hours=5, minutes=30))
BUILT_IN = {p["id"] for p in PRODUCTS}
UPLOADED = re.compile(r"/photos/([0-9a-f]{32})\.jpg")
_failures: deque = deque()


# ---------- signing in ----------
def _slow(password: str, salt: bytes = b"bellevoix-admin") -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


_remembered = lru_cache(maxsize=2)(_slow)


def _first() -> bytes | None:
    password = os.getenv("ADMIN_PASSWORD", "")
    return _remembered(password) if len(password) >= 12 else None


def _own(first: bytes) -> tuple[bytes, bytes] | None:
    """The salt and hash of the password chosen in Settings, while ADMIN_PASSWORD is still the one it replaced."""
    with SessionLocal() as db:
        row = db.get(Setting, "admin_password")
    if not row:
        return None
    salt, digest, replaced = row.value.split("$")
    same = hmac.compare_digest(replaced, hashlib.sha256(first).hexdigest())
    return (bytes.fromhex(salt), bytes.fromhex(digest)) if same else None


def key() -> bytes | None:
    """Signs the cookie. It needs both the server's secret and the database, and changes with the password."""
    first = _first()
    own = _own(first) if first else None
    return hmac.new(first, own[1], hashlib.sha256).digest() if own else first


def _right(password: str) -> bool:
    first = _first()
    salt, digest = _own(first) or (b"bellevoix-admin", first)
    return hmac.compare_digest(_slow(password, salt), digest)


def _sign(secret: bytes, expires: str) -> str:
    return hmac.new(secret, f"admin:{expires}".encode(), hashlib.sha256).hexdigest()


def signed_in(request: Request) -> bool:
    secret, (expires, _, mark) = key(), request.cookies.get(COOKIE, "").partition(".")
    if not secret or not re.fullmatch(r"[0-9]{1,12}", expires):
        return False
    return hmac.compare_digest(mark.encode(), _sign(secret, expires).encode()) and int(expires) > time.time()


def owner(request: Request):
    if not signed_in(request):
        raise HTTPException(401, "Please sign in to the admin portal.")


def get_db():
    with SessionLocal() as db:
        yield db


router = APIRouter(prefix="/api/admin")
inside = APIRouter(dependencies=[Depends(owner)])  # everything here needs the owner


class Password(BaseModel):
    password: str = Field(max_length=200)
    stay: bool = False


class NewPassword(BaseModel):
    current: str = Field(max_length=200)
    new: str = Field(min_length=12, max_length=200)


def _check(password: str):
    # Counted for everyone together, so changing address does not give more guesses.
    while _failures and time.monotonic() - _failures[0] > 600:
        _failures.popleft()
    if len(_failures) >= 10:
        raise HTTPException(429, "Too many wrong passwords. Please try again in ten minutes.")
    if not _right(password):
        _failures.append(time.monotonic())
        raise HTTPException(401, "That password is incorrect.")


def _welcome(response: Response, hours: int):
    expires = str(int(time.time()) + hours * 3600)
    response.set_cookie(COOKIE, f"{expires}.{_sign(key(), expires)}", max_age=hours * 3600, httponly=True,
                        samesite="strict", path="/api/admin", secure=bool(os.getenv("RENDER")))


@router.get("/session")
def session(request: Request):
    return {"open": key() is not None, "signed_in": signed_in(request)}


@router.post("/login", status_code=204)
def login(data: Password, response: Response):
    if not _first():
        raise HTTPException(503, "The portal is closed. Set ADMIN_PASSWORD (12 characters or more) to open it.")
    _check(data.password)
    _welcome(response, STAY if data.stay else HOURS)


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/api/admin")


# ---------- settings ----------
def choices(db: Session) -> dict:
    return {"values": settings.read(db), "defaults": settings.DEFAULTS,
            "themes": [{"id": k, "name": name, "colours": [a, b, "#cfa85a"]} for k, (name, a, b) in settings.THEMES.items()]}


@inside.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    return {**choices(db), "own_password": _own(_first()) is not None}


@inside.put("/settings")
def save_settings(site: settings.Site, db: Session = Depends(get_db)):
    return settings.write(db, site)


@inside.put("/password", status_code=204)
def change_password(data: NewPassword, response: Response, db: Session = Depends(get_db)):
    """The current password is asked for again, so an unlocked screen is not enough. Other devices are signed out."""
    try:
        _check(data.current)
    except HTTPException as error:  # 401 would look like an ended session
        raise HTTPException(422 if error.status_code == 401 else 429, error.detail.replace("That password", "The current password"))
    if data.new == data.current:
        raise HTTPException(422, "Please choose a password that is different from the current one.")
    salt = secrets.token_bytes(16)
    db.merge(Setting(name="admin_password", value="$".join((salt.hex(), _slow(data.new, salt).hex(), hashlib.sha256(_first()).hexdigest()))))
    db.commit()
    _welcome(response, HOURS)


# ---------- sales ----------
def tally(orders, kinds: dict, days: int, all_orders: int, low) -> dict:
    """Totals, daily sales and best sellers. Cancelled orders are not counted as sales."""
    if days not in (7, 30, 90):
        raise HTTPException(422, "Choose 7, 30 or 90 days.")
    today = now().astimezone(INDIA).date()
    first = today - timedelta(days=days - 1)
    daily = {first + timedelta(days=i): [0, 0] for i in range(days)}
    pieces, categories = defaultdict(lambda: [0, 0]), defaultdict(int)
    current, before, cancelled = [0, 0, 0], [0, 0], 0
    for o in orders:
        made = o.created_at if o.created_at.tzinfo else o.created_at.replace(tzinfo=timezone.utc)
        day = made.astimezone(INDIA).date()
        if o.status == "Cancelled":
            cancelled += day >= first
        elif day >= first:
            daily.setdefault(day, [0, 0])
            daily[day][0] += 1
            daily[day][1] += o.total
            current[0] += 1
            current[1] += o.total
            for i in o.items:
                current[2] += i.quantity
                pieces[i.name][0] += i.quantity
                pieces[i.name][1] += i.quantity * i.unit_price
                categories[kinds.get(i.product_id, "Other")] += i.quantity * i.unit_price
        elif day >= first - timedelta(days=days):
            before[0] += 1
            before[1] += o.total
    return {"orders": current[0], "sales": current[1], "items": current[2], "cancelled": cancelled,
            "before": {"orders": before[0], "sales": before[1]},
            "all_orders": all_orders,
            "daily": [{"date": d.isoformat(), "orders": n, "sales": s} for d, (n, s) in sorted(daily.items())],
            "best": [{"name": n, "quantity": q, "sales": s} for n, (q, s) in sorted(pieces.items(), key=lambda p: (-p[1][0], -p[1][1]))[:8]],
            "categories": [{"name": n, "sales": s} for n, s in sorted(categories.items(), key=lambda c: -c[1])],
            "low": [{"name": n, "stock": s} for n, s in low]}


@inside.get("/sales")
def sales(days: int = 30, db: Session = Depends(get_db)):
    since = now() - timedelta(days=min(days, 90) * 2 + 1)
    low = db.execute(select(Product.name, Product.stock).where(Product.hidden.is_(False), Product.stock < LOW)
                     .order_by(Product.stock, Product.name)).all()
    return tally(db.scalars(select(Order).where(Order.created_at >= since)), dict(db.execute(select(Product.id, Product.category)).all()),
                 days, db.scalar(select(func.count()).select_from(Order)), low)


# ---------- inventory ----------
class Piece(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    category: Literal[tuple(CATEGORIES)]
    colour: str = Field(min_length=2, max_length=30)
    hex: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    price: int = Field(ge=1, le=10_000_000)
    stock: int = Field(ge=0, le=9999)
    occasions: list[Literal[tuple(OCCASIONS)]] = Field(min_length=1)
    sizes: list[str] = Field(min_length=1, max_length=8)
    description: str = Field(min_length=10, max_length=600)
    image: str
    hidden: bool = False

    @field_validator("name", "colour", "description", mode="before")
    @classmethod
    def tidy(cls, value):
        return " ".join(value.split()) if isinstance(value, str) else value

    @field_validator("sizes")
    @classmethod
    def plain_sizes(cls, value):
        if any(not re.fullmatch(r"[A-Za-z0-9 ./-]{1,12}", s) for s in value):
            raise ValueError("Sizes can only use letters and numbers.")
        return list(dict.fromkeys(value))

    def row(self) -> dict:
        return {**self.model_dump(), "occasions": ",".join(dict.fromkeys(self.occasions)), "sizes": ",".join(self.sizes)}


def view(p: Product) -> dict:
    return {**p.public(), "stock": p.stock, "hidden": p.hidden, "built_in": p.id in BUILT_IN}


def check_photo(db: Session, image: str):
    found = UPLOADED.fullmatch(image)
    if not found or not db.get(Photo, found[1]):
        raise HTTPException(422, "Please choose a photo for this piece.")


def drop_photo(db: Session, image: str):
    """Forget an uploaded photo once no piece uses it."""
    found = UPLOADED.fullmatch(image)
    if found and not db.scalar(select(func.count()).select_from(Product).where(Product.image == image)):
        db.execute(delete(Photo).where(Photo.id == found[1]))


def shelf(rows) -> dict:
    return {"pieces": [view(p) for p in rows], "categories": list(CATEGORIES), "occasions": list(OCCASIONS), "low": LOW,
            "colours": {c.title(): value[0] for c, value in COLOURS.items()}}


@inside.get("/pieces")
def pieces(db: Session = Depends(get_db)):
    return shelf(db.scalars(select(Product).order_by(Product.position)))


@inside.post("/pieces", status_code=201)
def add_piece(data: Piece, db: Session = Depends(get_db)):
    check_photo(db, data.image)
    slug = re.sub(r"[^a-z0-9]+", "-", data.name.lower()).strip("-")[:48] or "piece"
    if db.get(Product, slug):
        slug += "-" + secrets.token_hex(3)
    first = db.scalar(select(func.min(Product.position))) or 0
    piece = Product(id=slug, position=first - 1, **data.row())  # new pieces come first in the shop
    db.add(piece)
    db.commit()
    return view(piece)


@inside.patch("/pieces/{piece_id}")
def change_piece(piece_id: str, changes: dict, db: Session = Depends(get_db)):
    """Only the fields sent are changed, so an order placed meanwhile keeps its stock change."""
    piece = db.get(Product, piece_id)
    if not piece:
        raise HTTPException(404, "That piece could not be found.")
    changes = {k: v for k, v in changes.items() if k in Piece.model_fields}
    try:
        row = Piece.model_validate({**view(piece), **changes}).row()
    except ValidationError as problem:
        raise HTTPException(422, [{"loc": e["loc"], "msg": e["msg"]} for e in problem.errors()])
    old = piece.image
    if "image" in changes and row["image"] != piece.public()["image"]:
        check_photo(db, row["image"])
    else:
        changes.pop("image", None)
    for name in changes:
        setattr(piece, name, row[name])
    db.flush()
    if "image" in changes:
        drop_photo(db, old)
    db.commit()
    return view(piece)


@inside.delete("/pieces/{piece_id}", status_code=204)
def delete_piece(piece_id: str, db: Session = Depends(get_db)):
    piece = db.get(Product, piece_id)
    if not piece:
        raise HTTPException(404, "That piece could not be found.")
    if piece_id in BUILT_IN:
        raise HTTPException(409, "This is one of the original pieces. Hide it from the shop instead.")
    if db.scalar(select(func.count()).select_from(OrderItem).where(OrderItem.product_id == piece_id)):
        raise HTTPException(409, "Someone has ordered this piece, so its record is kept. Hide it from the shop instead.")
    db.execute(delete(BagItem).where(BagItem.product_id == piece_id))
    image = piece.image
    db.delete(piece)
    db.flush()
    drop_photo(db, image)
    db.commit()


def tidy_photo(raw: bytes) -> bytes:
    """Re-draw the picture as a web-sized JPEG. This also removes hidden data such as location."""
    try:
        image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        image = None
    if image is None:
        raise HTTPException(422, "This file couldn't be read. Please use a JPG, PNG or WebP photo.")
    if min(image.shape[:2]) < 400:
        raise HTTPException(422, "This photo is too small to look sharp. Please use one at least 400 pixels wide.")
    scale = min(1, 1400 / max(image.shape[:2]))
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 84])[1].tobytes()


@inside.post("/photos", status_code=201)
async def add_photo(request: Request, db: Session = Depends(get_db)):
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_UPLOAD:
            raise HTTPException(413, "Please choose a photo under 10 MB.")
    data = await run_in_threadpool(tidy_photo, bytes(raw))
    photo = Photo(id=secrets.token_hex(16), data=data)
    db.add(photo)
    await run_in_threadpool(db.commit)
    return {"image": f"/photos/{photo.id}.jpg"}


# ---------- orders ----------
STEPS = ("Confirmed", "Packed", "Shipped", "Delivered")


class Step(BaseModel):
    status: Literal[STEPS]


def ticket(o: Order, email: str) -> dict:
    return {"id": o.id, "status": o.status, "total": o.total, "created_at": o.created_at.isoformat(), "email": email,
            "recipient": o.recipient, "phone": o.phone, "address": o.address, "delivery": o.delivery,
            "items": [{"name": i.name, "size": i.size, "quantity": i.quantity} for i in o.items]}


@inside.get("/orders")
def orders(db: Session = Depends(get_db)):
    rows = db.execute(select(Order, User.email).join(User, User.id == Order.user_id)
                      .order_by(Order.created_at.desc()).limit(200)).all()
    return {"steps": STEPS, "orders": [ticket(o, email) for o, email in rows]}


@inside.patch("/orders/{order_id}")
def move_order(order_id: str, data: Step, db: Session = Depends(get_db)):
    changed = db.execute(update(Order).where(Order.id == order_id, Order.status != "Cancelled").values(status=data.status))
    if changed.rowcount != 1:
        raise HTTPException(409, "This order was cancelled or does not exist.")
    db.commit()
    return {"id": order_id, "status": data.status}


router.include_router(inside)
