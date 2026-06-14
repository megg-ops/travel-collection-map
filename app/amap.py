"""高德 URI 拼装。

使用 uri.amap.com 公共 URI（手机点开唤起高德 App）。
实测：网页端打开可能要求登录；手机端唤起 App 通常顺滑（App 已登录）。
演示建议用手机；兜底用复制店名+城市到剪贴板。
"""
from urllib.parse import quote


def search_url(keyword: str, city: str | None = None) -> str:
    """高德搜索 URI：打开后在高德里搜该地点。"""
    params = f"keyword={quote(keyword)}"
    if city:
        params += f"&city={quote(city)}"
    return f"https://uri.amap.com/search?{params}"


def navigation_url(keyword: str, city: str | None = None) -> str:
    """高德导航 URI：直接发起导航到该地点。"""
    params = f"keyword={quote(keyword)}"
    if city:
        params += f"&city={quote(city)}"
    params += "&mode=car&coordinate=gaode&callnative=1"
    return f"https://uri.amap.com/navigation?{params}"
