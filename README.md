# 跨平台旅行收藏地图 — 黑客松 demo 后端

把小红书截图变成地图上一个能跳高德导航的点。

## 链路（全程无 LLM）

```
小红书截图 → RapidOCR 抓文字 → 规则提取店名+城市 → 高德 URI（点击跳高德）
```

## 技术栈

- **FastAPI** + **uvicorn**（后端）
- **RapidOCR**（OCR，onnxruntime，WSL2 实测 352M、3.5s/张、不踩 paddle 坑）
- **高德 URI**（`uri.amap.com`，手机唤起 App；免 key 但网页端可能要登录）

## 安装 & 运行

```bash
uv add fastapi 'uvicorn[standard]' rapidocr-onnxruntime pillow python-multipart
uv run uvicorn app.main:app --reload --port 8000
```

## API

### `POST /recognize`

上传截图，返回提取结果 + 高德链接。

```bash
curl -F "file=@sample.jpg" http://localhost:8000/recognize
```

返回：
```json
{
  "shop": "东茅街茶馆",
  "city": "长沙",
  "amap_search_url": "https://uri.amap.com/search?keyword=...",
  "amap_nav_url": "https://uri.amap.com/navigation?keyword=...",
  "texts": ["..."]
}
```

### `GET /health`

健康检查。

## 提取规则（`app/extract.py`）

基于真实小红书截图 OCR 验证：

1. **过滤噪音**：低置信度、纯数字/时间、纯英文、单字
2. **店名**：优先「标题特征块」（含"打卡/探店"动词前缀 或 书名号《》），清理后得店名 —— 避开招牌艺术字乱序（"馆茶街茅東"）的干扰
3. **城市**：城市字典命中（"长沙""成都"等）

## 已知限制（黑客松 demo 专用）

- **识别范围**：只对"店名写在标题/正文文案里"的图文笔记有效；纯图片笔记、招牌艺术字为主的截图抓不准
- **店名提取**：规则粗糙，依赖精选截图；赛后要换 LLM 或更强 POI 兜底
- **高德登录**：网页端 `uri.amap.com` 可能要求登录；手机端唤起 App 通常顺滑
- **点的位置**：地图上点不按真实经纬度，按城市分组（演示"收藏在哪些城市"）

## 快速开始（完整 demo）

需要 **2 个终端**，先起后端再起前端。

### 终端 A — 后端

```bash
uv sync                                                    # 装后端依赖
uv run uvicorn app.main:app --port 8000 --host 0.0.0.0     # 起 API（localhost:8000）
```

### 终端 B — 前端

```bash
cd frontend
bun install        # 或 npm install
bun run dev        # 或 npm run dev  →  http://localhost:5173
```

### 验证（浏览器打开 http://localhost:5173）

1. 底部中间 `+` → 导入 →「选择截图导入」→ 选一张小红书截图
2. 识别确认弹窗（店名 / 城市 / 类型）→「确认保存，加入地图」
3. 点列表里该地点的导航按钮 → 跳高德

> 手机演示：前端默认 fetch `localhost:8000`，手机访问需配 vite proxy（`/recognize` → 后端），否则手机连不上后端。

## 团队分工对接（4 人）

| 角色 | 对接这个后端的哪里 |
|---|---|
| A 识别 | `app/ocr.py` + `app/extract.py`（调优规则、扩城市/后缀字典） |
| B POI+后端 | `app/main.py` + `app/amap.py`（加高德 key 兜底、加 POI 精确经纬度） |
| C 前端 | 调 `POST /recognize`，拿 `shop/city/amap_*_url` 渲染点 + 点击跳转 |
| D 数据+演示 | 准备 5-10 张精选截图，演示用手机点 URL 唤起高德 App |
