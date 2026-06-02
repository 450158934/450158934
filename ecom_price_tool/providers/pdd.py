from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..http import HttpClient
from ..models import Product
from .base import ProviderError, SearchRequest


@dataclass(frozen=True)
class PDDProvider:
    platform: str = "pdd"
    client: HttpClient = HttpClient()

    def search(self, req: SearchRequest) -> list[Product]:
        kw = req.keyword.strip()
        if not kw:
            raise ProviderError("拼多多搜索关键词不能为空")

        url = f"https://mobile.yangkeduo.com/search_result.html?search_key={quote_plus(kw)}"
        html = self.client.get_text(url, headers={"Referer": "https://mobile.yangkeduo.com/"})
        soup = BeautifulSoup(html, "html.parser")
        data_el = soup.select_one('script#__NEXT_DATA__[type="application/json"]')
        if not data_el or not data_el.string:
            raise ProviderError("拼多多页面未发现 __NEXT_DATA__（可能触发反爬或页面结构变化）")

        raw = json.loads(data_el.string)
        goods_list = _find_goods_list(raw)
        if not goods_list:
            raise ProviderError("拼多多页面解析未找到商品列表")

        now = datetime.now(timezone.utc)
        out: list[Product] = []
        for g in goods_list[: req.limit]:
            title = str(g.get("goodsName") or g.get("goods_name") or "").strip()
            price = _parse_pdd_price(g)
            if not title or price is None:
                continue
            goods_id = str(g.get("goodsId") or g.get("goods_id") or "").strip() or None
            url2 = f"https://mobile.yangkeduo.com/goods.html?goods_id={goods_id}" if goods_id else url
            sales = _parse_pdd_sales(g)

            out.append(
                Product(
                    platform=self.platform,
                    title=title,
                    price=price,
                    sales=sales,
                    shop_name=None,
                    shop_rating=None,
                    url=url2,
                    product_id=goods_id,
                    fetched_at=now,
                    extra={},
                )
            )

        if not out:
            raise ProviderError("拼多多结果构造为空")
        return out


def _parse_pdd_price(g: dict) -> float | None:
    for k in ["minGroupPrice", "min_group_price", "price"]:
        if k in g and g[k] is not None:
            v = g[k]
            try:
                fv = float(v)
            except Exception:
                continue
            if fv > 1000:
                return round(fv / 100.0, 2)
            return fv
    return None


def _parse_pdd_sales(g: dict) -> int | None:
    for k in ["salesTip", "sales_tip", "soldQuantity", "sold_quantity"]:
        v = g.get(k)
        if not v:
            continue
        s = str(v)
        s = s.replace("已拼", "").replace("件", "").replace("+", "").strip()
        m = re.search(r"([\d.]+)(万)?", s)
        if not m:
            continue
        n = float(m.group(1))
        if m.group(2) == "万":
            n *= 10000
        return int(n)
    return None


def _find_goods_list(obj: object) -> list[dict]:
    queue: list[object] = [obj]
    while queue:
        cur = queue.pop(0)
        if isinstance(cur, dict):
            for k, v in cur.items():
                if k in {"goodsList", "goods_list", "goods_list_v2"} and isinstance(v, list):
                    if v and isinstance(v[0], dict) and ("goodsName" in v[0] or "goods_name" in v[0]):
                        return v
                if isinstance(v, (dict, list)):
                    queue.append(v)
        elif isinstance(cur, list):
            for v in cur:
                if isinstance(v, (dict, list)):
                    queue.append(v)
    return []
