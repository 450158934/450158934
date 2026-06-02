from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .models import PriceObservation, Product
from .pipeline import CompareResult, Recommendation


def result_to_dict(result: CompareResult, *, histories: dict[str, list[PriceObservation]] | None = None) -> dict[str, Any]:
    histories = histories or {}
    return {
        "keyword": result.keyword,
        "products": [product_to_dict(p) for p in result.products],
        "groups": [
            {
                "group_key": g.group_key,
                "title_hint": g.title_hint,
                "items": [product_to_dict(p) for p in g.items],
            }
            for g in result.groups
        ],
        "recommendations": [recommendation_to_dict(r) for r in result.recommendations],
        "histories": {
            k: [
                {
                    "price": o.price,
                    "observed_at": o.observed_at.isoformat(),
                }
                for o in v
            ]
            for k, v in histories.items()
        },
    }


def product_to_dict(p: Product) -> dict[str, Any]:
    return {
        "platform": p.platform,
        "title": p.title,
        "price": p.price,
        "sales": p.sales,
        "shop_name": p.shop_name,
        "shop_rating": p.shop_rating,
        "url": p.url,
        "product_id": p.product_id,
        "fetched_at": p.fetched_at.isoformat(),
        "extra": dict(p.extra),
        "key": p.key(),
    }


def recommendation_to_dict(r: Recommendation) -> dict[str, Any]:
    return {
        "value_score": r.value_score,
        "reason": r.reason,
        "product": product_to_dict(r.product),
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path: Path, products: list[Product]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "platform",
                "title",
                "price",
                "sales",
                "shop_name",
                "shop_rating",
                "url",
                "product_id",
                "fetched_at",
                "key",
            ],
        )
        w.writeheader()
        for p in products:
            w.writerow(
                {
                    "platform": p.platform,
                    "title": p.title,
                    "price": p.price,
                    "sales": p.sales,
                    "shop_name": p.shop_name,
                    "shop_rating": p.shop_rating,
                    "url": p.url,
                    "product_id": p.product_id,
                    "fetched_at": p.fetched_at.isoformat(),
                    "key": p.key(),
                }
            )


def write_html(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_render_html(payload), encoding="utf-8")


def _render_html(payload: dict[str, Any]) -> str:
    safe_json = json.dumps(payload, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>电商价格对比 - {payload.get("keyword","")}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
    <style>
      body {{ font-family: -apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica,Arial,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif; margin: 20px; }}
      .grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
      table {{ border-collapse: collapse; width: 100%; }}
      th, td {{ border: 1px solid #eee; padding: 8px; font-size: 14px; vertical-align: top; }}
      th {{ background: #fafafa; text-align: left; }}
      a {{ color: #0b57d0; text-decoration: none; }}
      .tag {{ display: inline-block; padding: 2px 8px; border-radius: 999px; background: #f2f6ff; color: #1a4fd6; font-size: 12px; }}
    </style>
  </head>
  <body>
    <h2>关键词：{payload.get("keyword","")}</h2>
    <div class="grid">
      <div>
        <h3>性价比推荐</h3>
        <table id="rec-table">
          <thead><tr><th>#</th><th>平台</th><th>商品</th><th>价格</th><th>理由</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
      <div>
        <h3>价格趋势（推荐 Top1）</h3>
        <canvas id="trend" height="120"></canvas>
      </div>
      <div>
        <h3>全量结果（价格升序）</h3>
        <table id="prod-table">
          <thead><tr><th>平台</th><th>商品</th><th>价格</th><th>销量</th><th>店铺</th><th>评分</th><th>链接</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
    <script>
      const payload = {safe_json};
      const recTbody = document.querySelector("#rec-table tbody");
      (payload.recommendations || []).forEach((r, idx) => {{
        const p = r.product;
        const tr = document.createElement("tr");
        tr.innerHTML = `<td>${{idx+1}}</td>
          <td><span class="tag">${{p.platform}}</span></td>
          <td>${{escapeHtml(p.title)}}</td>
          <td>${{p.price}}</td>
          <td>${{escapeHtml(r.reason)}}</td>`;
        recTbody.appendChild(tr);
      }});

      const prodTbody = document.querySelector("#prod-table tbody");
      (payload.products || []).forEach((p) => {{
        const tr = document.createElement("tr");
        tr.innerHTML = `<td><span class="tag">${{p.platform}}</span></td>
          <td>${{escapeHtml(p.title)}}</td>
          <td>${{p.price}}</td>
          <td>${{p.sales ?? ""}}</td>
          <td>${{escapeHtml(p.shop_name ?? "")}}</td>
          <td>${{p.shop_rating ?? ""}}</td>
          <td><a href="${{p.url}}" target="_blank" rel="noreferrer">打开</a></td>`;
        prodTbody.appendChild(tr);
      }});

      const top1 = payload.recommendations?.[0]?.product;
      const hist = top1 ? (payload.histories?.[top1.key] || []) : [];
      const labels = hist.map(x => new Date(x.observed_at).toLocaleString());
      const values = hist.map(x => x.price);
      const ctx = document.getElementById("trend");
      new Chart(ctx, {{
        type: "line",
        data: {{
          labels,
          datasets: [{{
            label: top1 ? `${{top1.platform}}：${{top1.title}}` : "无数据",
            data: values,
            borderColor: "#1a4fd6",
            tension: 0.2,
          }}]
        }},
        options: {{
          responsive: true,
          plugins: {{
            legend: {{ display: true }},
          }},
          scales: {{
            y: {{ beginAtZero: false }}
          }}
        }}
      }});

      function escapeHtml(s) {{
        return String(s)
          .replaceAll("&", "&amp;")
          .replaceAll("<", "&lt;")
          .replaceAll(">", "&gt;")
          .replaceAll('"', "&quot;")
          .replaceAll("'", "&#039;");
      }}
    </script>
  </body>
</html>
"""
