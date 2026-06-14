"""RapidOCR 封装。

实测：在 WSL2 上单张小红书截图约 3.5s（检测 1.1s + 识别 2.3s），
中文正文置信度 0.97-1.00，质量足够提取店名+城市。
"""
from rapidocr_onnxruntime import RapidOCR

_engine = None


def get_engine() -> RapidOCR:
    """单例加载 OCR 引擎（首次加载约 2-3s，后续复用）。"""
    global _engine
    if _engine is None:
        _engine = RapidOCR()
    return _engine


def ocr_image(img_path: str) -> tuple[list[tuple[str, float]], list[float]]:
    """对图片做 OCR。

    返回: ([(text, score), ...], elapse)
        elapse = [det_time, cls_time, rec_time]
    """
    engine = get_engine()
    result, elapse = engine(img_path)
    if not result:
        return [], elapse or []
    texts = [(text, score) for _box, text, score in result]
    return texts, elapse
