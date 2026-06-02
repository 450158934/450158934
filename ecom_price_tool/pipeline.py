from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .models import Product


_TITLE_CLEAN_RE = re.compile(r"[^\w\u4e00-\u9fff]+", re.U)


@dataclass(frozen=True)
class CompareResult:
    keyword: str
    products: list[Product]
    groups: list["ProductGroup"]
    recommendations: list["Recommendation"]


@dataclass(frozen=True)
class ProductGroup:
    group_key: str
    title_hint: str
    items: list[Product]


@dataclass(frozen=True)
class Recommendation:
    product: Product
    value_score: float
    reason: str


def clean_dedupe_sort(products: list[Product]) -> list[Product]:
    best_by_key: dict[str, Product] = {}
    for p in products:
        k = p.key()
        prev = best_by_key.get(k)
        if prev is None or p.price < prev.price:
            best_by_key[k] = p
    out = list(best_by_key.values())
    out.sort(key=lambda x: x.price)
    return out


def group_for_comparison(products: list[Product]) -> list[ProductGroup]:
    buckets: dict[str, list[Product]] = {}
    for p in products:
        gk = group_key(p.title)
        buckets.setdefault(gk, []).append(p)

    groups: list[ProductGroup] = []
    for gk, items in buckets.items():
        items.sort(key=lambda x: x.price)
        title_hint = items[0].title if items else gk
        groups.append(ProductGroup(group_key=gk, title_hint=title_hint, items=items))
    groups.sort(key=lambda g: (g.items[0].price if g.items else 1e18, -len(g.items)))
    return groups


def recommend(products: list[Product], *, top_n: int = 5) -> list[Recommendation]:
    scored: list[Recommendation] = []
    for p in products:
        sales = p.sales if p.sales is not None else 0
        rating = p.shop_rating if p.shop_rating is not None else 4.5
        score = _value_score(price=p.price, sales=sales, rating=rating)
        reason = _reason(price=p.price, sales=sales, rating=rating)
        scored.append(Recommendation(product=p, value_score=score, reason=reason))
    scored.sort(key=lambda r: r.value_score, reverse=True)
    return scored[:top_n]


def build_compare_result(keyword: str, products: list[Product]) -> CompareResult:
    cleaned = clean_dedupe_sort(products)
    groups = group_for_comparison(cleaned)
    recs = recommend(cleaned)
    return CompareResult(keyword=keyword, products=cleaned, groups=groups, recommendations=recs)


def group_key(title: str) -> str:
    s = normalize_title(title)
    return s[:32] if len(s) > 32 else s


def normalize_title(title: str) -> str:
    s = title.lower().strip()
    s = _TITLE_CLEAN_RE.sub("", s)
    return s


def _value_score(*, price: float, sales: int, rating: float) -> float:
    price = max(price, 0.01)
    return (rating * math.log1p(max(sales, 0) + 10)) / price


def _reason(*, price: float, sales: int, rating: float) -> str:
    parts: list[str] = [f"价格 {price:.2f}"]
    if sales:
        parts.append(f"销量 {sales}")
    parts.append(f"店铺评分 {rating:.1f}")
    return "，".join(parts)
