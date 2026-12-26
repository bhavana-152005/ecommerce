"""Bellevoix Couture: store API, stylist and colour analysis."""
import base64
import hashlib
import hmac
import itertools
import json
import os
import re
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import admin, colour, google, languages, mailer, mirror, settings, stylist, tour
from .catalogue import PRODUCTS
from .db import (BagItem, Base, Order, OrderItem, Photo, Product, SessionLocal, User,
                 Visit, engine, now)

STATIC = Path(__file__).parent / "static"
COOKIE = "bellevoix_session"
SECURE = bool(os.getenv("RENDER")) or os.getenv("COOKIE_SECURE") == "1"
MAX_PHOTO = 8 * 1024 * 1024


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        # Only missing pieces are added: the owner's prices and stock are never overwritten.
        known = set(db.scalars(select(Product.id)))
        for place, row in enumerate(PRODUCTS):
            if row["id"] not in known:
                db.add(Product(position=place, **row))
        db.commit()
    yield


app = FastAPI(title="Bellevoix Couture", lifespan=lifespan)
app.include_router(admin.router)
app.include_router(tour.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path not in ("/docs", "/redoc"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob: data:; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def get_db():
    with SessionLocal() as db:
        yield db


# ---------- rate limiting and passwords ----------
_hits: dict[str, deque] = defaultdict(deque)


def limit(request: Request, name: str, per_minute: int):
    if len(_hits) > 5000:
        _hits.clear()
    who = request.client.host if request.client else "unknown"
    hits, t = _hits[f"{name}:{who}"], time.monotonic()
    while hits and t - hits[0] > 60:
        hits.popleft()
    if len(hits) >= per_minute:
        raise HTTPException(429, "Too many requests. Please wait a minute and try again.")
    hits.append(t)


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}${digest.hex()}"


def password_matches(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split("$")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


DUMMY_HASH = hash_password(secrets.token_hex(8))


# ---------- sessions ----------
def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_visit(request: Request, db: Session = Depends(get_db)) -> Visit | None:
    token = request.cookies.get(COOKIE)
    visit = db.get(Visit, _hash(token)) if token else None
    if visit and visit.expires_at.replace(tzinfo=timezone.utc) < now():
        return None
    return visit


def start_visit(db: Session, response: Response, user_id: int | None = None) -> Visit:
    token = secrets.token_urlsafe(32)
    visit = Visit(token_hash=_hash(token), user_id=user_id, expires_at=now() + timedelta(days=14))
    db.add(visit)
    response.set_cookie(COOKIE, token, max_age=14 * 86400, httponly=True,
                        samesite="lax", secure=SECURE)
    return visit


def owner_of(visit: Visit) -> str:
    return f"user:{visit.user_id}" if visit.user_id else f"visit:{visit.token_hash}"


def require_user(visit: Visit | None = Depends(current_visit), db: Session = Depends(get_db)) -> User:
    user = db.get(User, visit.user_id) if visit and visit.user_id else None
    if not user:
        raise HTTPException(401, "Please sign in to continue.")
    return user


def sign_in(db: Session, response: Response, user: User, old: Visit | None):
    """Start a fresh session and carry the guest bag over to the account."""
    owner = f"user:{user.id}"
    if old:
        if not old.user_id:
            for item in db.scalars(select(BagItem).where(BagItem.owner == owner_of(old))).all():
                mine = db.scalar(select(BagItem).where(
                    BagItem.owner == owner, BagItem.product_id == item.product_id,
                    BagItem.size == item.size))
                if mine:
                    mine.quantity = min(5, mine.quantity + item.quantity)
                    db.delete(item)
                else:
                    item.owner = owner
        db.delete(old)
    start_visit(db, response, user.id)


class SignUp(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name", "email")
    @classmethod
    def tidy(cls, value: str) -> str:
        return value.strip()

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", value):
            raise ValueError("Please enter a valid email address.")
        return value.lower()


class SignIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


@app.post("/api/signup", status_code=201)
def signup(data: SignUp, request: Request, response: Response, db: Session = Depends(get_db),
           visit: Visit | None = Depends(current_visit)):
    limit(request, "auth", 15)
    user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists.")
    sign_in(db, response, user, visit)
    db.commit()
    return {"name": user.name, "email": user.email}


@app.post("/api/login")
def login(data: SignIn, request: Request, response: Response, db: Session = Depends(get_db),
          visit: Visit | None = Depends(current_visit)):
    limit(request, "auth", 15)
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    if user and user.locked_until and user.locked_until.replace(tzinfo=timezone.utc) > now():
        raise HTTPException(429, "Too many failed attempts. Please try again in five minutes.")
    # Always do the slow hash, so timing does not reveal which emails exist.
    if not password_matches(data.password, user.password_hash if user else DUMMY_HASH) or not user:
        if user:
            user.failed_logins += 1
            if user.failed_logins >= 5:
                user.failed_logins, user.locked_until = 0, now() + timedelta(minutes=5)
            db.commit()
        raise HTTPException(401, "The email or password is incorrect.")
    user.failed_logins, user.locked_until = 0, None
    sign_in(db, response, user, visit)
    db.commit()
    return {"name": user.name, "email": user.email}


GOOGLE_COOKIE = "bellevoix_google"


def google_callback(request: Request) -> str:
    base = os.getenv("RENDER_EXTERNAL_URL") or str(request.base_url)
    return base.rstrip("/") + "/api/google/callback"


@app.get("/api/google/start", include_in_schema=False)
def google_start(request: Request, next: str = ""):
    limit(request, "auth", 15)
    if not google.enabled():
        raise HTTPException(404, "Google sign-in is not switched on.")
    address, keep = google.begin(google_callback(request))
    response = RedirectResponse(address, 303)
    place = "checkout" if next == "/checkout" else "account"
    response.set_cookie(GOOGLE_COOKIE, f"{place}.{keep}", max_age=600, httponly=True, samesite="lax",
                        secure=SECURE, path="/api/google")
    return response


@app.get("/api/google/callback", include_in_schema=False)
def google_done(request: Request, code: str = "", state: str = "", db: Session = Depends(get_db),
                visit: Visit | None = Depends(current_visit)):
    limit(request, "auth", 15)
    place, _, kept = request.cookies.get(GOOGLE_COOKIE, "").partition(".")
    place = "/checkout" if place == "checkout" else "/account"
    try:
        if not google.enabled():
            raise google.GoogleError("Not switched on.")
        person = google.finish(code, state, kept, google_callback(request))
        user = db.scalar(select(User).where(User.google_id == person["id"]))
        if not user:
            user = db.scalar(select(User).where(User.email == person["email"]))
            if user and user.google_id:
                raise google.GoogleError("This email belongs to another Google account.")
            if user:
                # Anyone could have typed this email at sign-up. Google has now proved who owns it,
                # so the old password and any open sessions stop working.
                user.password_hash, user.google_id = hash_password(secrets.token_urlsafe(32)), person["id"]
                for old in db.scalars(select(Visit).where(Visit.user_id == user.id)).all():
                    if visit is None or old.token_hash != visit.token_hash:
                        db.delete(old)
            else:
                user = User(name=person["name"], email=person["email"], google_id=person["id"],
                            password_hash=hash_password(secrets.token_urlsafe(32)))
                db.add(user)
                db.flush()
        response = RedirectResponse(place, 303)
        sign_in(db, response, user, visit)
        db.commit()
    except (google.GoogleError, IntegrityError):
        db.rollback()
        response = RedirectResponse("/account?google=failed" + ("&next=/checkout" if place == "/checkout" else ""), 303)
    response.delete_cookie(GOOGLE_COOKIE, path="/api/google")
    return response


@app.post("/api/logout", status_code=204)
def logout(response: Response, db: Session = Depends(get_db), visit: Visit | None = Depends(current_visit)):
    if visit:
        db.delete(visit)
        db.commit()
    response.delete_cookie(COOKIE)


@app.get("/api/me")
def me(db: Session = Depends(get_db), visit: Visit | None = Depends(current_visit)):
    user = db.get(User, visit.user_id) if visit and visit.user_id else None
    return {"user": {"name": user.name, "email": user.email} if user else None}


# ---------- catalogue ----------
def all_products(db: Session) -> list[dict]:
    return [p.public() for p in db.scalars(select(Product).where(Product.hidden.is_(False)).order_by(Product.position))]


@app.get("/api/products")
def products(db: Session = Depends(get_db)):
    return all_products(db)


# ---------- bag ----------
class AddItem(BaseModel):
    product_id: str = Field(max_length=60)
    size: str = Field(max_length=12)
    quantity: int = Field(1, ge=1, le=5)


class ChangeItem(BaseModel):
    quantity: int = Field(ge=0, le=5)


def bag_items(db: Session, visit: Visit | None) -> list[BagItem]:
    if not visit:
        return []
    return list(db.scalars(select(BagItem).where(BagItem.owner == owner_of(visit)).order_by(BagItem.id)))


def bag_view(items: list[BagItem]) -> dict:
    return {"items": [{"id": i.id, "size": i.size, "quantity": i.quantity,
                       "product": i.product.public(), "line_total": i.quantity * i.product.price}
                      for i in items],
            "count": sum(i.quantity for i in items),
            "total": sum(i.quantity * i.product.price for i in items)}


@app.get("/api/bag")
def get_bag(db: Session = Depends(get_db), visit: Visit | None = Depends(current_visit)):
    return bag_view(bag_items(db, visit))


@app.post("/api/bag", status_code=201)
def add_to_bag(data: AddItem, response: Response, db: Session = Depends(get_db),
               visit: Visit | None = Depends(current_visit)):
    product = db.get(Product, data.product_id)
    if not product or product.hidden:
        raise HTTPException(404, "That piece could not be found.")
    if data.size not in product.sizes.split(","):
        raise HTTPException(422, "Please choose one of the available sizes.")
    visit = visit or start_visit(db, response)
    db.flush()
    item = db.scalar(select(BagItem).where(BagItem.owner == owner_of(visit),
                                           BagItem.product_id == product.id, BagItem.size == data.size))
    wanted = data.quantity + (item.quantity if item else 0)
    if wanted > min(5, product.stock):
        raise HTTPException(409, "No more of this piece can be added right now.")
    if item:
        item.quantity = wanted
    else:
        db.add(BagItem(owner=owner_of(visit), product_id=product.id, size=data.size, quantity=wanted))
    db.commit()
    return bag_view(bag_items(db, visit))


@app.patch("/api/bag/{item_id}")
def change_bag(item_id: int, data: ChangeItem, db: Session = Depends(get_db),
               visit: Visit | None = Depends(current_visit)):
    item = db.get(BagItem, item_id)
    if not item or not visit or item.owner != owner_of(visit):
        raise HTTPException(404, "That item is not in your bag.")
    if data.quantity == 0:
        db.delete(item)
    elif data.quantity > item.product.stock:
        raise HTTPException(409, "No more of this piece can be added right now.")
    else:
        item.quantity = data.quantity
    db.commit()
    return bag_view(bag_items(db, visit))


# ---------- orders ----------
class Checkout(BaseModel):
    recipient: str = Field(min_length=2, max_length=80)
    phone: str = Field(pattern=r"^\+?[0-9][0-9 \-]{8,16}$")
    address: str = Field(min_length=10, max_length=220)
    landmark: str = Field("", max_length=80)
    city: str = Field(min_length=2, max_length=60)
    state: str = Field(min_length=2, max_length=60)
    pincode: str = Field(pattern=r"^[1-9][0-9]{5}$")
    delivery: Literal["standard", "express"] = "standard"

    @field_validator("*", mode="before")
    @classmethod
    def tidy(cls, value):
        return value.strip() if isinstance(value, str) else value


DELIVERY_FEES = {"standard": 0, "express": 499}


def order_view(o: Order) -> dict:
    return {"id": o.id, "status": o.status, "total": o.total, "created_at": o.created_at.isoformat(),
            "recipient": o.recipient, "address": o.address, "delivery": o.delivery, "delivery_fee": o.delivery_fee,
            "items": [{"name": i.name, "size": i.size, "quantity": i.quantity,
                       "unit_price": i.unit_price} for i in o.items]}


@app.post("/api/orders", status_code=201)
def place_order(data: Checkout, db: Session = Depends(get_db), user: User = Depends(require_user)):
    """Everything here is one transaction: the order is saved whole or not at all."""
    items = list(db.scalars(select(BagItem).where(BagItem.owner == f"user:{user.id}")
                            .order_by(BagItem.product_id)))
    if not items:
        raise HTTPException(400, "Your bag is empty.")
    recent = db.scalar(select(func.count()).select_from(Order).where(
        Order.user_id == user.id, Order.created_at > now() - timedelta(hours=1)))
    if recent >= 10:
        raise HTTPException(429, "That's a lot of orders for one hour. Please try again a little later.")
    fee = DELIVERY_FEES[data.delivery]
    place = [data.address, data.landmark, data.city, f"{data.state} {data.pincode}"]
    order = Order(id="BLV" + secrets.token_hex(4).upper(), user_id=user.id, status="Confirmed",
                  recipient=data.recipient, phone=data.phone,
                  address=", ".join(p for p in place if p),
                  delivery=data.delivery, delivery_fee=fee, total=fee)
    for item in items:
        # The stock check and the change are one statement, so two people
        # cannot both buy the last piece.
        taken = db.execute(update(Product).where(Product.id == item.product_id, Product.stock >= item.quantity,
                                                  Product.hidden.is_(False))
                           .values(stock=Product.stock - item.quantity)
                           .execution_options(synchronize_session=False))
        if taken.rowcount != 1:
            db.rollback()
            raise HTTPException(409, f"{item.product.name} has just sold out. Please update your bag.")
        order.items.append(OrderItem(product_id=item.product_id, name=item.product.name, size=item.size,
                                     quantity=item.quantity, unit_price=item.product.price))
        order.total += item.quantity * item.product.price
    db.add(order)
    # Delete exactly what was bought; if a second click already bought it, stop.
    cleared = db.execute(delete(BagItem).where(BagItem.id.in_([i.id for i in items]))
                         .execution_options(synchronize_session=False))
    if cleared.rowcount != len(items):
        db.rollback()
        raise HTTPException(409, "This bag has already been ordered.")
    db.commit()
    # Only after the order is safely saved, so there is one email for each real order.
    view = order_view(order)
    return {**view, "email_sent": mailer.send_confirmation(user.email, view)}


@app.get("/api/orders")
def my_orders(db: Session = Depends(get_db), user: User = Depends(require_user)):
    return [order_view(o) for o in db.scalars(
        select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc()))]


@app.post("/api/orders/{order_id}/cancel")
def cancel_order(order_id: str, db: Session = Depends(get_db), user: User = Depends(require_user)):
    changed = db.execute(update(Order).where(Order.id == order_id, Order.user_id == user.id,
                                             Order.status == "Confirmed").values(status="Cancelled"))
    if changed.rowcount != 1:
        raise HTTPException(404, "There is no open order with that number.")
    order = db.get(Order, order_id)
    for item in order.items:
        db.execute(update(Product).where(Product.id == item.product_id)
                   .values(stock=Product.stock + item.quantity))
    db.commit()
    return order_view(order)


# ---------- stylist and colour analysis ----------
class Turn(BaseModel):
    role: Literal["you", "sol"]
    text: str = Field(max_length=1500)


class Ask(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    context: dict = Field(default_factory=dict)
    history: list[Turn] = Field(default_factory=list, max_length=20)
    lang: str = Field(default="auto", max_length=5)
    mood: Literal[stylist.MOODS] | None = None  # how a voice message sounded
    aloud: bool = False  # the answer will be spoken by our own voice, so its connection is opened now


@app.post("/api/stylist")
def ask_stylist(data: Ask, request: Request, db: Session = Depends(get_db)):
    limit(request, "stylist", 30)
    if data.aloud:
        stylist.get_ready()
    answer = stylist.reply(data.message, data.context, all_products(db),
                           [t.model_dump() for t in data.history], data.lang, data.mood)
    # Only words Sol really said can be turned into speech, so the voice
    # service cannot be used by others for free.
    return {**answer, "voice": sign(answer["text"])}


MAX_SOUND = 2 * 1024 * 1024
SOUNDS = {"audio/webm": "audio/webm", "audio/ogg": "audio/ogg", "audio/mp4": "audio/m4a", "audio/wav": "audio/wav"}


@app.post("/api/listen")
async def listen(request: Request, consent: bool = False, lang: str = "auto"):
    """Turns a voice recording into words. Like a photo, it is only ever held in memory."""
    if not consent:
        raise HTTPException(403, "Please read and accept the voice privacy note first.")
    limit(request, "listen", 10)
    kind = SOUNDS.get(request.headers.get("content-type", "").split(";")[0].strip().lower())
    if not kind:
        raise HTTPException(415, "Sol can't play this kind of recording.")
    if not stylist.ai_enabled():
        raise HTTPException(503, "Voice recording is not switched on yet.")
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_SOUND:
            raise HTTPException(413, "Please keep your message under a minute.")
    heard = await run_in_threadpool(stylist.listen, bytes(raw), kind, lang)
    if not heard:
        raise HTTPException(422, "I couldn't hear that clearly. Could you try once more?")
    return {"text": heard[0], "mood": heard[1]}


VOICE_KEY = secrets.token_bytes(32)


def sign(words: str) -> str:
    return hmac.new(VOICE_KEY, words.encode(), hashlib.sha256).hexdigest()


class Say(BaseModel):
    text: str = Field(min_length=1, max_length=1500)
    voice: str = Field(max_length=64)


@app.post("/api/voice")
def voice(data: Say, request: Request):
    if not hmac.compare_digest(data.voice.encode(), sign(data.text).encode()):
        raise HTTPException(403, "Sol can only say his own words.")
    limit(request, "voice", 12)
    sound = stylist.speak(data.text)
    first = next(sound, None)  # wait for the first piece, so a failure is still a clear answer
    if first is None:
        raise HTTPException(503, "Sol's voice is resting.")
    lines = (json.dumps({"to": piece} if isinstance(piece, int) else {"sound": base64.b64encode(piece).decode()}) + "\n"
             for piece in itertools.chain([first], sound))  # each line is sound, or how far into the words the next sound reaches
    return StreamingResponse(lines, media_type="application/x-ndjson", headers={"X-Rate": str(stylist.VOICE_RATE)})


@app.post("/api/colour-analysis")
async def analyse_colour(request: Request, consent: bool = False,
                         jewellery: Literal["gold", "silver", "unsure"] = "unsure",
                         skin: Literal["fair", "light", "medium", "tan", "deep"] | None = None,
                         veins: Literal["green", "blue"] | None = None, cloth: Literal["cream", "white"] | None = None,
                         white_x: float | None = None, white_y: float | None = None,
                         sizes: str | None = Query(None, pattern=r"^\d{1,8}(,\d{1,8}){1,2}$"),
                         db: Session = Depends(get_db)):
    """The photo is the raw request body. Up to three photos of one person can follow each other; `sizes` says where each ends. It is only ever held in memory: a form
    upload is avoided because large ones are spooled to a temporary file."""
    if not consent:
        raise HTTPException(403, "Please read and accept the photo privacy note first.")
    limit(request, "colour", 12)
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_PHOTO:
            raise HTTPException(413, "Please choose a photo under 8 MB.")
    white = (white_x, white_y) if white_x is not None and white_y is not None else None
    ends = [int(n) for n in sizes.split(",")] if sizes else [len(raw)]
    if sum(ends) != len(raw):
        raise HTTPException(422, "The photos didn't arrive completely. Please try again.")
    photos = [bytes(raw[sum(ends[:i]):sum(ends[:i + 1])]) for i in range(len(ends))]
    try:
        result = await run_in_threadpool(colour.analyse, photos[0], jewellery, white, skin, veins, cloth, tuple(photos[1:]))
    except colour.PhotoProblem as problem:
        raise HTTPException(422, str(problem))
    result.pop("measured")
    result["products"] = stylist.pieces_for(result, await run_in_threadpool(all_products, db))
    result["says"] = stylist.describe(result)
    result["voice"] = sign(result["says"])
    return result


class Shade(BaseModel):
    """One colour and the person's result. No photo is sent."""
    hex: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    skin_hex: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    season: Literal[tuple(colour.SEASONS)]
    undertone: Literal["Warm", "Cool", "Neutral"]
    contrast: Literal["High", "Medium", "Soft"]
    clarity: float = Field(ge=0, le=1)


@app.post("/api/colour-check")
def colour_check(data: Shade, request: Request):
    limit(request, "shade", 60)
    return mirror.check(data.hex.upper(), data.skin_hex.upper(), data.model_dump(include={"undertone", "contrast", "clarity"}), data.season)


@app.get("/api/config")
def config():
    return {"ai_chat": stylist.ai_enabled(), "google": google.enabled(),
            "languages": [{"code": c, "name": own, "tag": tag} for c, (_, own, tag) in languages.LANGUAGES.items()],
            "greeting": {"text": stylist.GREETING, "voice": sign(stylist.GREETING)}}


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}


# ---------- pages ----------
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/photos/{photo_id}.jpg", include_in_schema=False)
def photo(photo_id: str, db: Session = Depends(get_db)):
    found = db.get(Photo, photo_id)
    if not found:
        raise HTTPException(404, "Not found")
    return Response(found.data, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/admin", include_in_schema=False)
@app.get("/settings", include_in_schema=False)
def admin_page(db: Session = Depends(get_db)):
    return HTMLResponse(settings.render("admin.html", db), headers={"Cache-Control": "no-cache"})


@app.get("/{path:path}", include_in_schema=False)
def page(path: str, db: Session = Depends(get_db)):
    if path.startswith("api/"):
        return JSONResponse({"detail": "Not found"}, 404)
    return HTMLResponse(settings.render("index.html", db), headers={"Cache-Control": "no-cache"})
