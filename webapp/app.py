from __future__ import annotations

from pathlib import Path
import sys

from flask import Flask, jsonify, render_template, request

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from ecom_price_tool.engine import RunOptions, run
from ecom_price_tool.report import result_to_dict


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/sample")
    def sample():
        p = Path(__file__).resolve().parent / "static" / "sample_result.json"
        return jsonify(_read_json(p))

    @app.post("/api/search")
    def search():
        body = request.get_json(force=True, silent=True) or {}
        keyword = str(body.get("keyword") or "").strip()
        if not keyword:
            return jsonify({"error": "keyword 不能为空"}), 400

        providers = body.get("providers") or ["jd", "taobao", "pdd"]
        if isinstance(providers, str):
            providers = [x.strip() for x in providers.split(",") if x.strip()]
        demo = bool(body.get("demo"))
        limit = int(body.get("limit") or 20)

        opt = RunOptions(
            keyword=keyword,
            providers=list(providers),
            limit_per_provider=limit,
            demo=demo,
            demo_fallback=True,
            db_path=Path(".data/prices.sqlite"),
        )
        result, histories = run(opt)
        return jsonify(result_to_dict(result, histories=histories))

    return app


def _read_json(p: Path):
    import json

    return json.loads(p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8000, debug=False)
