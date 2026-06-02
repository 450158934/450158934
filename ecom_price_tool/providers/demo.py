from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ..models import Product
from ..pipeline import normalize_title
from .base import ProviderError, SearchRequest


@dataclass(frozen=True)
class DemoProvider:
    platform: str = "demo"

    def search(self, req: SearchRequest) -> list[Product]:
        items = _load_demo_items()
        kw = normalize_title(req.keyword)
        filtered = [it for it in items if kw in normalize_title(it["title"])] if kw else items
        now = datetime.now(timezone.utc)
        out: list[Product] = []
        for it in filtered[: req.limit]:
            out.append(
                Product(
                    platform=it["platform"],
                    title=it["title"],
                    price=float(it["price"]),
                    sales=int(it["sales"]) if it.get("sales") is not None else None,
                    shop_name=it.get("shop_name"),
                    shop_rating=float(it["shop_rating"]) if it.get("shop_rating") is not None else None,
                    url=it["url"],
                    product_id=it.get("product_id"),
                    fetched_at=now,
                    extra={"source": "demo"},
                )
            )
        if not out:
            raise ProviderError("demo 数据集未匹配到商品")
        return out


def _load_demo_items() -> list[dict]:
    p = Path(__file__).resolve().parent.parent / "data" / "demo_products.json"
    return json.loads(p.read_text(encoding="utf-8"))
