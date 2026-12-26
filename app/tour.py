"""A view-only tour of the owner's portal, open to anyone at /admin?tour.

It can only read. The orders and sales are made up here and never stored, so no customer,
real order or password can appear. The pieces are the ones already on show in the shop.
"""
import random
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import admin, settings
from .catalogue import PRODUCTS
from .db import Order, OrderItem, Product, now

router = APIRouter(prefix="/api/demo")
CITIES = ("Hyderabad", "Bengaluru", "Mumbai", "Delhi", "Chennai", "Pune", "Kolkata", "Jaipur")
KINDS = {p["id"]: p["category"] for p in PRODUCTS}


def sample_orders(count: int = 190) -> list[Order]:
    """The same made-up orders each time, newest first, spread over the last six months."""
    dice, made = random.Random(7), []
    popular = dice.sample(PRODUCTS, 14)
    ages = sorted(180 * dice.random() ** 1.35 for _ in range(count))
    for place, age in enumerate(ages):
        status = "Confirmed" if age < 1 else "Packed" if age < 2.5 else "Shipped" if age < 6 else "Delivered"
        if dice.random() < .06:
            status = "Cancelled"
        pieces = [dice.choice(popular if dice.random() < .7 else PRODUCTS) for _ in range(dice.choice((1, 1, 1, 2)))]
        items = [OrderItem(product_id=p["id"], name=p["name"], size=dice.choice(p["sizes"].split(",")), quantity=1, unit_price=p["price"])
                 for p in {p["id"]: p for p in pieces}.values()]
        express = dice.random() < .3
        fee, number = 499 if express else 0, count - place
        made.append(Order(id=f"SAMPLE{number:04}", status=status, recipient=f"Sample customer {number}", phone="Phone hidden",
                          address=f"Address hidden, {dice.choice(CITIES)}", delivery="express" if express else "standard", delivery_fee=fee,
                          total=fee + sum(i.unit_price for i in items), created_at=now() - timedelta(days=age), items=items))
    return made


def on_show(db: Session) -> list[Product]:
    return list(db.scalars(select(Product).where(Product.hidden.is_(False)).order_by(Product.position)))


@router.get("/sales")
def sales(days: int = 30, db: Session = Depends(admin.get_db)):
    made = sample_orders()
    low = sorted(((p.name, p.stock) for p in on_show(db) if p.stock < admin.LOW), key=lambda p: (p[1], p[0]))
    return admin.tally(made, KINDS, days, len(made), low)


@router.get("/pieces")
def pieces(db: Session = Depends(admin.get_db)):
    return admin.shelf(on_show(db))


@router.get("/orders")
def orders():
    return {"steps": admin.STEPS, "orders": [admin.ticket(o, f"customer{o.id[6:]}@example.com") for o in sample_orders()[:30]]}


@router.get("/settings")
def look(db: Session = Depends(admin.get_db)):
    return admin.choices(db)
