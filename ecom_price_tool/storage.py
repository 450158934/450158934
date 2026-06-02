from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .models import PriceObservation, Product


SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  product_key TEXT PRIMARY KEY,
  platform TEXT NOT NULL,
  title TEXT NOT NULL,
  url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS price_observations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  product_key TEXT NOT NULL,
  price REAL NOT NULL,
  observed_at TEXT NOT NULL,
  FOREIGN KEY(product_key) REFERENCES products(product_key)
);

CREATE INDEX IF NOT EXISTS idx_price_observations_key_time
  ON price_observations(product_key, observed_at);
"""


@dataclass(frozen=True)
class Storage:
    db_path: Path

    def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(SCHEMA)

    def save_products(self, products: list[Product]) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA foreign_keys=ON")
            for p in products:
                conn.execute(
                    "INSERT INTO products(product_key, platform, title, url) VALUES(?,?,?,?) "
                    "ON CONFLICT(product_key) DO UPDATE SET title=excluded.title, url=excluded.url",
                    (p.key(), p.platform, p.title, p.url),
                )
                conn.execute(
                    "INSERT INTO price_observations(product_key, price, observed_at) VALUES(?,?,?)",
                    (p.key(), float(p.price), p.fetched_at.isoformat()),
                )

    def get_history(self, product_key: str, *, limit: int = 120) -> list[PriceObservation]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT p.platform, p.title, p.url, o.price, o.observed_at "
                "FROM price_observations o JOIN products p ON p.product_key=o.product_key "
                "WHERE o.product_key=? ORDER BY o.observed_at ASC LIMIT ?",
                (product_key, limit),
            ).fetchall()

        out: list[PriceObservation] = []
        for platform, title, url, price, observed_at in rows:
            out.append(
                PriceObservation(
                    product_key=product_key,
                    platform=platform,
                    title=title,
                    url=url,
                    price=float(price),
                    observed_at=datetime.fromisoformat(observed_at),
                )
            )
        return out
