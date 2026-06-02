## 电商商品价格自动化采集与对比工具

包含：

- 命令行工具：按关键词搜索采集（京东/淘宝/拼多多），清洗去重、横向对比、性价比推荐，输出 JSON/CSV/HTML 报告
- 演示网页：输入关键词后现场运行（后端调用同一采集/对比引擎），并内置示例数据与示例结果

### 1) 安装

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

### 2) 命令行使用

离线 Demo（稳定可复现）：

```bash
python -m ecom_price_tool "小米13" --demo --out out_demo
```

尝试真实采集（三站可能触发反爬，失败自动回退 Demo 数据）：

```bash
python -m ecom_price_tool "小米13" --out out_real
```

输出：

- out_demo/result.json
- out_demo/products.csv
- out_demo/report.html

### 3) 启动演示网页

```bash
python webapp/app.py
```

然后打开：`http://localhost:8000/`

### 4) 架构说明（简版）

- Provider 层：各平台搜索页解析与价格接口（见 [providers](file:///workspace/ecom_price_tool/providers)）
- Pipeline 层：清洗去重、分组横向对比、性价比评分（见 [pipeline.py](file:///workspace/ecom_price_tool/pipeline.py)）
- Storage 层：SQLite 保存价格历史，用于趋势图（见 [storage.py](file:///workspace/ecom_price_tool/storage.py)）
- Report 层：导出 JSON/CSV/HTML；HTML 使用 Chart.js 绘制趋势图（见 [report.py](file:///workspace/ecom_price_tool/report.py)）

### 5) 合规提示

真实电商平台对自动化抓取有严格限制。本项目仅用于技术演示与学习，请确保遵守目标站点的条款、robots、以及所在地区法律法规。
