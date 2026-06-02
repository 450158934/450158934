from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .models import PriceObservation, Product
from .pipeline import CompareResult, build_compare_result
from .providers import DemoProvider, JDProvider, PDDProvider, ProviderError, TaobaoProvider
from .providers.base import SearchRequest
from .storage import Storage


PROVIDER_REGISTRY = {
    "jd": JDProvider,
    "taobao": TaobaoProvider,
    "pdd": PDDProvider,
}


@dataclass(frozen=True)
class RunOptions:
    keyword: str
    providers: list[str]
    limit_per_provider: int = 20
    demo: bool = False
    demo_fallback: bool = True
    db_path: Path | None = None


def run(options: RunOptions) -> tuple[CompareResult, dict[str, list[PriceObservation]]]:
    products: list[Product] = []
    errors: list[str] = []
    req = SearchRequest(keyword=options.keyword, limit=options.limit_per_provider)

    if options.demo:
        demo = DemoProvider()
        products.extend(demo.search(req))
    else:
        for p in options.providers:
            p = p.strip().lower()
            if p not in PROVIDER_REGISTRY:
                errors.append(f"未知平台：{p}")
                continue
            provider = PROVIDER_REGISTRY[p]()  # type: ignore[call-arg]
            try:
                products.extend(provider.search(req))
            except Exception as e:
                errors.append(f"{p} 采集失败：{e}")

        if not products and options.demo_fallback:
            demo = DemoProvider()
            products.extend(demo.search(req))

    if not products:
        raise RuntimeError("无采集结果；" + ("；".join(errors) if errors else ""))

    result = build_compare_result(options.keyword, products)

    histories: dict[str, list[PriceObservation]] = {}
    if options.db_path is not None:
        st = Storage(options.db_path)
        st.init()
        st.save_products(result.products)
        for r in result.recommendations[:1]:
            histories[r.product.key()] = st.get_history(r.product.key())
    else:
        now = datetime.now(timezone.utc)
        if result.recommendations:
            p = result.recommendations[0].product
            histories[p.key()] = [
                PriceObservation(
                    product_key=p.key(),
                    platform=p.platform,
                    title=p.title,
                    url=p.url,
                    price=p.price,
                    observed_at=now,
                )
            ]

    return result, histories
