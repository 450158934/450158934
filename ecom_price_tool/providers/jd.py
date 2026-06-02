from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..http import HttpClient
from ..models import Product
from .base import ProviderError, SearchRequest


_SKU_RE = re.compile(r"(\d+)")


@dataclass(frozen=True)
class JDProvider:
    platform: str = "jd"
    client: HttpClient = HttpClient()

    def search(self, req: SearchRequest) -> list[Product]:
        kw = req.keyword.strip()
        if not kw:
            raise ProviderError("京东搜索关键词不能为空")

        url = f"https://search.jd.com/Search?keyword={quote_plus(kw)}&enc=utf-8"
        html = self.client.get_text(url, headers={"Referer": "https://www.jd.com/"})
        soup = BeautifulSoup(html, "html.parser")
        items = soup.select("li.gl-item")
        now = datetime.now(timezone.utc)

        products: list[Product] = []
        skus: list[str] = []
        tmp: list[dict] = []
        for li in items:
            sku = li.get("data-sku")
            if not sku:
                continue
            m = _SKU_RE.search(sku)
            if not m:
                continue
            sku = m.group(1)
            title_el = li.select_one("div.p-name em")
            a_el = li.select_one("div.p-img a")
            shop_el = li.select_one("div.p-shop a")
            commit_el = li.select_one("div.p-commit strong a")

            title = title_el.get_text(strip=True) if title_el else ""
            href = a_el.get("href") if a_el else ""
            if href.startswith("//"):
                href = "https:" + href
            if href and href.startswith("/"):
                href = "https://item.jd.com" + href
            shop_name = shop_el.get_text(strip=True) if shop_el else None

            sales = None
            if commit_el:
                s = commit_el.get_text(strip=True)
                sales = _parse_jd_commit_as_sales(s)

            skus.append(sku)
            tmp.append(
                {
                    "sku": sku,
                    "title": title,
                    "url": href or f"https://item.jd.com/{sku}.html",
                    "shop_name": shop_name,
                    "sales": sales,
                }
            )
            if len(tmp) >= req.limit:
                break

        if not tmp:
            raise ProviderError("京东页面解析失败或无结果（可能触发反爬）")

        price_map = _fetch_prices(self.client, skus)
        for it in tmp:
            price = price_map.get(it["sku"])
            if price is None:
                continue
            products.append(
                Product(
                    platform=self.platform,
                    title=it["title"],
                    price=price,
                    sales=it["sales"],
                    shop_name=it["shop_name"],
                    shop_rating=None,
                    url=it["url"],
                    product_id=it["sku"],
                    fetched_at=now,
                    extra={},
                )
            )

        if not products:
            raise ProviderError("京东价格接口返回为空（可能触发反爬）")
        return products


def _fetch_prices(client: HttpClient, skus: list[str]) -> dict[str, float]:
    if not skus:
        return {}
    ids = ",".join([f"J_{s}" for s in skus[:100]])
    url = f"https://p.3.cn/prices/mgets?skuIds={ids}"
    data = client.get_json(url, headers={"Referer": "https://search.jd.com/"})
    out: dict[str, float] = {}
    for row in data or []:
        sku_id = str(row.get("id") or "")
        price = row.get("p")
        if not sku_id.startswith("J_") or price is None:
            continue
        sku = sku_id[2:]
        try:
            out[sku] = float(price)
        except Exception:
            continue
    return out


def _parse_jd_commit_as_sales(s: str) -> int | None:
    s = s.replace("+", "").strip()
    m = re.search(r"([\d.]+)(万)?", s)
    if not m:
        return None
    v = float(m.group(1))
    if m.group(2) == "万":
        v *= 10000
    return int(v)
