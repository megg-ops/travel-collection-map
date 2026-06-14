"""店名 + 城市提取规则（无 LLM）。

基于真实小红书截图 OCR 验证：
  - 正文/标题置信度高（0.97-1.00），招牌艺术字会乱序（"馆茶街茅東"）
  - 所以策略是「优先标题特征块」，避开招牌噪音
  - 标题结构示例：「打卡《爸爸当家》东茅街茶馆」→ 去书名号 + 去动词前缀 → 「东茅街茶馆」

这是黑客松 demo 的粗糙规则，依赖「精选截图（标题/正文写明店名）」。
泛化能力有限，赛后要换 LLM 或更强的 POI 兜底。
"""
import re

# 主要城市（可扩展，命中即返回）
CITIES = [
    "长沙", "成都", "北京", "上海", "广州", "深圳", "杭州", "重庆",
    "武汉", "西安", "南京", "苏州", "天津", "厦门", "青岛", "昆明",
    "郑州", "合肥", "福州", "南昌", "济南", "太原", "沈阳", "哈尔滨",
    "兰州", "贵阳", "南宁", "海口", "三亚", "拉萨", "乌鲁木齐", "大连",
    "宁波", "无锡", "佛山", "东莞", "珠海", "泉州", "烟台", "温州",
]

# 店名常见后缀（长的优先匹配，避免"馆"吃掉"茶馆"）
SHOP_SUFFIXES = [
    "茶馆", "茶室", "咖啡", "餐厅", "酒馆", "酒吧", "甜品", "烘焙",
    "面馆", "米粉", "烧烤", "书屋", "客栈", "民宿", "酒店", "会所",
    "工坊", "面包", "汉堡", " sushi", "火锅", "串串", "冒菜", "小吃",
    "馆", "店", "铺", "局", "房", "堂", "斋", "阁", "轩",
]

# 标题常见动词前缀（出现这些说明是标题，清理后即店名）
PREFIX_VERBS = ["打卡", "探店", "推荐", "安利", "种草", "测评", "发现",
                "宝藏", "隐藏", "必吃", "必去", "必打卡", "网红", "私藏",
                "绝绝子", "宝藏店"]


def filter_noise(texts: list[tuple[str, float]], min_score: float = 0.7) -> list[str]:
    """过滤噪音：低置信度、纯数字/时间、纯英文、单字。"""
    cleaned = []
    for text, score in texts:
        if score < min_score:
            continue
        t = text.strip()
        if len(t) <= 1:
            continue
        # 纯数字 / 时间（13:19, 1151, 1:11:00）
        if re.fullmatch(r"[\d\s:.\-/]+", t):
            continue
        # 纯英文/字母数字（5G, RWTemp 等）
        if re.fullmatch(r"[a-zA-Z0-9\s]+", t):
            continue
        cleaned.append(t)
    return cleaned


def extract_city(texts: list[str]) -> str | None:
    """从文本里提取城市（命中城市字典即返回）。"""
    joined = "".join(texts)
    for city in CITIES:
        if city in joined:
            return city
    return None


def _clean_segment(text: str) -> str:
    """清理一段文本：去书名号《》、方括号【】、动词前缀。"""
    text = re.sub(r"《[^》]*》", "", text)
    text = re.sub(r"【[^】]*】", "", text)
    text = re.sub(r"\([^)]*\)", "", text)  # 英文括号
    for v in PREFIX_VERBS:
        if text.startswith(v):
            text = text[len(v):]
            break
    return text.strip()


def _extract_name_with_suffix(text: str) -> str | None:
    """从清理后的文本里，提取以店名后缀结尾的最短有意义片段。

    例：「东茅街茶馆」→「东茅街茶馆」
        「东茅街茶馆没想到就在国金」→「东茅街茶馆」
    """
    earliest_idx, earliest_suf = None, None
    for suf in SHOP_SUFFIXES:
        idx = text.find(suf)
        if idx >= 0 and (earliest_idx is None or idx < earliest_idx):
            earliest_idx, earliest_suf = idx, suf
    if earliest_idx is None:
        return None
    end = earliest_idx + len(earliest_suf)
    # 后缀往前取店名：遇标点/空格停，否则最多往前 8 字
    prefix = text[:earliest_idx]
    marks = list(re.finditer(r"[，。！？、\s,.!?；;]", prefix))
    start = marks[-1].end() if marks else max(0, earliest_idx - 8)
    name = text[start:end]
    return name if len(name) >= 2 else None


def extract_shop(texts: list[str]) -> str | None:
    """提取店名。

    策略1（首选）：找含「动词前缀」或「书名号」的标题特征块 → 清理 → 店名。
                   这能避开招牌艺术字乱序的干扰（标题/正文有正确版本）。
    策略2（兜底）：按后缀匹配，短块优先（标题通常比正文短）。
    """
    # 策略1：标题特征
    for t in texts:
        has_verb = any(t.startswith(v) for v in PREFIX_VERBS)
        has_book = ("《" in t) or ("【" in t)
        if has_verb or has_book:
            name = _extract_name_with_suffix(_clean_segment(t))
            if name and len(name) >= 2:
                return name

    # 策略2：后缀匹配
    candidates = [t for t in texts if any(s in t for s in SHOP_SUFFIXES)]
    candidates.sort(key=len)  # 短的优先（倾向标题）
    for c in candidates:
        name = _extract_name_with_suffix(_clean_segment(c))
        if name and len(name) >= 2:
            return name
    return None


CAT_KEYWORDS = [
    # 顺序敏感：具体的在前，宽泛的（馆/店）兜底在后，避免「茶馆」被 food 抢
    ("cafe",    ["咖啡", "茶馆", "茶室", "奶茶", "茶颜", "拿铁", "饮品"]),
    ("dessert", ["点心", "麻薯", "甜品", "糕点", "烘焙", "面包", "酥", "茶点"]),
    ("sight",   ["博物馆", "艺术馆", "美术馆", "纪念馆", "故居", "公园", "山", "洲", "塔", "寺", "阁"]),
    ("tour",    ["古镇", "老街", "景区", "夜市", "商圈", "广场"]),
    ("food",    ["馆", "餐厅", "炒肉", "面", "粉", "烧烤", "小吃", "炒菜", "湘菜", "火锅", "店"]),
]


def guess_cat(shop: str | None) -> str:
    """从店名猜类别（cat），给前端选图标/颜色。无匹配降级 food。"""
    if not shop:
        return "food"
    for cat, kws in CAT_KEYWORDS:
        for kw in kws:
            if kw in shop:
                return cat
    return "food"


def extract(texts: list[tuple[str, float]]) -> dict:
    """主提取函数。

    返回: {"shop": str|None, "city": str|None, "cat": str, "texts": [...]}
    """
    cleaned = filter_noise(texts)
    shop = extract_shop(cleaned)
    return {
        "shop": shop,
        "city": extract_city(cleaned),
        "cat": guess_cat(shop),
        "texts": cleaned,
    }
