"""FastAPI 入口。

POST /recognize  上传小红书截图 → { shop, city, amap_search_url, amap_nav_url, texts }
GET  /health     健康检查
"""
import os
import tempfile

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .ocr import ocr_image
from .extract import extract
from . import amap

app = FastAPI(title="旅行收藏地图 demo")

# 黑客松前端可能独立跑（Vite/独立端口），放开 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RecognizeResult(BaseModel):
    shop: str | None
    city: str | None
    cat: str
    amap_search_url: str | None
    amap_nav_url: str | None
    texts: list[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/recognize", response_model=RecognizeResult)
async def recognize(file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename or "img.jpg")[1] or ".jpg"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        texts_scores, _elapse = ocr_image(tmp_path)
        if not texts_scores:
            raise HTTPException(status_code=422, detail="OCR 未识别到任何文字")
        result = extract(texts_scores)
        shop, city = result["shop"], result["city"]
        return RecognizeResult(
            shop=shop,
            city=city,
            cat=result["cat"],
            amap_search_url=amap.search_url(shop, city) if shop else None,
            amap_nav_url=amap.navigation_url(shop, city) if shop else None,
            texts=result["texts"],
        )
    finally:
        os.unlink(tmp_path)
