from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping


@dataclass(frozen=True)
class Product:
    platform: str
    title: str
    price: float
    sales: int | None
    shop_name: str | None
    shop_rating: float | None
    url: str
    product_id: str | None
    fetched_at: datetime
    extra: Mapping[str, Any]

    def key(self) -> str:
        if self.product_id:
            return f"{self.platform}:{self.product_id}"
        return f"{self.platform}:{self.url}"


@dataclass(frozen=True)
class PriceObservation:
    product_key: str
    platform: str
    title: str
    url: str
    price: float
    observed_at: datetime
