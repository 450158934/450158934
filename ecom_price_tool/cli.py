from __future__ import annotations

import argparse
from pathlib import Path

from .engine import RunOptions, run
from .report import result_to_dict, write_csv, write_html, write_json


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ecom-price", description="电商商品价格自动化采集与对比工具")
    p.add_argument("keyword", help="搜索关键词（如：小米13、iPhone15）")
    p.add_argument(
        "--providers",
        default="jd,taobao,pdd",
        help="平台列表（逗号分隔）：jd,taobao,pdd",
    )
    p.add_argument("--limit", type=int, default=20, help="每个平台最多抓取条数")
    p.add_argument("--out", default="out", help="输出目录")
    p.add_argument(
        "--format",
        default="all",
        choices=["all", "json", "csv", "html"],
        help="输出格式",
    )
    p.add_argument("--demo", action="store_true", help="仅使用内置示例数据（离线可用）")
    p.add_argument("--no-demo-fallback", action="store_true", help="真实采集失败时不自动回退示例数据")
    p.add_argument("--no-db", action="store_true", help="不写入本地 SQLite 价格历史库")
    p.add_argument(
        "--db",
        default=".data/prices.sqlite",
        help="SQLite 路径（用于价格趋势历史）",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    providers = [x.strip() for x in str(args.providers).split(",") if x.strip()]

    opt = RunOptions(
        keyword=args.keyword,
        providers=providers,
        limit_per_provider=int(args.limit),
        demo=bool(args.demo),
        demo_fallback=not bool(args.no_demo_fallback),
        db_path=None if args.no_db else Path(args.db),
    )

    result, histories = run(opt)
    payload = result_to_dict(result, histories=histories)

    if args.format in {"all", "json"}:
        write_json(out_dir / "result.json", payload)
    if args.format in {"all", "csv"}:
        write_csv(out_dir / "products.csv", result.products)
    if args.format in {"all", "html"}:
        write_html(out_dir / "report.html", payload)

    print(f"OK：{len(result.products)} 条（输出目录：{out_dir.resolve()}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
