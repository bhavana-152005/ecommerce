"""Database tables and connection.

PostgreSQL is used when DATABASE_URL is set; otherwise a local SQLite file.
"""
import os
from datetime import datetime, timezone

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, String, Text,
                        UniqueConstraint, create_engine, event)
from sqlalchemy.orm import (DeclarativeBase, Mapped, mapped_column,
                            relationship, sessionmaker)

url = os.getenv("DATABASE_URL", "sqlite:///bellevoix.db")
for prefix in ("postgres://", "postgresql://"):
    if url.startswith(prefix):
        url = "postgresql+psycopg://" + url[len(prefix):]

engine = create_engine(url, pool_pre_ping=True)
if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def _foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(engine, expire_on_commit=False)


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    failed_logins: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Visit(Base):
    """A browser session. Guests have one too, so they can fill a bag."""
    __tablename__ = "visits"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("price > 0"), CheckConstraint("stock >= 0"))
    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(30), index=True)
    colour: Mapped[str] = mapped_column(String(30))
    hex: Mapped[str] = mapped_column(String(7))
    price: Mapped[int]
    occasions: Mapped[str] = mapped_column(String(200))
    sizes: Mapped[str] = mapped_column(String(60))
    image: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text)
    stock: Mapped[int]

    def public(self) -> dict:
        return {"id": self.id, "name": self.name, "category": self.category,
                "colour": self.colour, "hex": self.hex, "price": self.price,
                "occasions": self.occasions.split(","), "sizes": self.sizes.split(","),
                "image": f"/static/img/{self.image}", "description": self.description,
                "in_stock": self.stock > 0}


class BagItem(Base):
    """owner is 'user:<id>' after sign-in, or 'visit:<hash>' for a guest."""
    __tablename__ = "bag_items"
    __table_args__ = (UniqueConstraint("owner", "product_id", "size"),
                      CheckConstraint("quantity BETWEEN 1 AND 5"))
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(80), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    size: Mapped[str] = mapped_column(String(12))
    quantity: Mapped[int]
    product: Mapped[Product] = relationship(lazy="joined")


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="Confirmed")
    recipient: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(20))
    address: Mapped[str] = mapped_column(String(500))
    delivery: Mapped[str] = mapped_column(String(10))
    delivery_fee: Mapped[int]
    total: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    items: Mapped[list["OrderItem"]] = relationship(lazy="selectin", cascade="all, delete-orphan")


class OrderItem(Base):
    """Name and price are copied, so old orders stay right if a price changes."""
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    name: Mapped[str] = mapped_column(String(120))
    size: Mapped[str] = mapped_column(String(12))
    quantity: Mapped[int]
    unit_price: Mapped[int]
