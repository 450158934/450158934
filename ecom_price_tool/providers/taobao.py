from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import quote_plus

from ..http import HttpClient
from ..models import Product
from .base import ProviderError, SearchRequest


_G_PAGE_CONFIG_RE = re.compile(r"g_page_config\s*=\s*(\{.*?\})\s*;\s*", re.S)


@dataclass(frozen=True)
class TaobaoProvider:
    platform: str = "taobao"
    client: HttpClient = HttpClient()

    def search(self, req: SearchRequest) -> list[Product]:
        kw = req.keyword.strip()
        if not kw:
            raise ProviderError("淘宝搜索关键词不能为空")

        url = f"https://s.taobao.com/search?q={quote_plus(kw)}"
        html = self.client.get_text(url, headers={"Referer": "https://www.taobao.com/"})
        m = _G_PAGE_CONFIG_RE.search(html)
        if not m:
            raise ProviderError("淘宝页面未发现 g_page_config（可能触发反爬或页面结构变化）")
        cfg = json.loads(m.group(1))

        auctions = (
            cfg.get("mods", {})
            .get("itemlist", {})
            .get("data", {})
            .get("auctions", [])
        )
        if not auctions:
            raise ProviderError("淘宝搜索结果为空或解析失败")

        now = datetime.now(timezone.utc)
        out: list[Product] = []
        for a in auctions[: req.limit]:
            title = str(a.get("raw_title") or a.get("title") or "").strip()
            price = _parse_price(a.get("view_price"))
            if price is None:
                continue
            sales = _parse_sales(str(a.get("view_sales") or ""))
            shop_name = str(a.get("nick") or "").strip() or None
            url2 = str(a.get("detail_url") or "").strip()
            if url2.startswith("//"):
                url2 = "https:" + url2
            product_id = str(a.get("nid") or "").strip() or None

            out.append(
                Product(
                    platform=self.platform,
                    title=title,
                    price=price,
                    sales=sales,
                    shop_name=shop_name,
                    shop_rating=None,
                    url=url2,
                    product_id=product_id,
                    fetched_at=now,
                    extra={},
                )
            )

        if not out:
            raise ProviderError("淘宝结果构造为空（可能字段缺失）")
        return out


def _parse_price(v: object) -> float | None:
    if v is None:
        return None
    s = str(v).strip()
    try:
        return float(s)
    except Exception:
        return None


def _parse_sales(s: str) -> int | None:
    s = s.strip()
    if not s:
        return None
    s = s.replace("人付款", "").replace("+", "")
    m = re.search(r"([\d.]+)(万)?", s)
    if not m:
        return None
    v = float(m.group(1))
    if m.group(2) == "万":
        v *= 10000
    return int(v)
