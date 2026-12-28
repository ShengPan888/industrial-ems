"""原文核对：检查大模型给出的数字、日期、时间是不是真的写在原文里。这里全是固定规则，不用大模型。"""
import re
import unicodedata

_中 = {c: i for i, c in enumerate("零一二三四五六七八九")} | {"两": 2, "〇": 0}
_数字 = r"(\d{1,2}|[零〇一二两三四五六七八九十]{1,3})"
时间词 = {"上午": ("00:00", "12:00"), "下午": ("12:00", "18:00"), "晚上": ("18:00", "24:00"), "全天": ("00:00", "24:00")}


def 整理(s):
    """统一全角半角，去掉空白，方便比较。"""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s or "")))


def 在原文中(引文, 原文):
    return bool(整理(引文)) and 整理(引文) in 整理(原文)


def _转数(s):
    if s.isdigit():
        return int(s)
    if "十" in s:
        a, b = s.split("十", 1)
        return (_中.get(a, 0) if a else 1) * 10 + (_中.get(b, 0) if b else 0)
    return _中.get(s, -1)


def 数字(s):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3})", "", 整理(re.sub(r"[\r\n]+", "；", str(s or "")))))]            # 换行处断开，免得表格上下两行的数字连在一起


def 日期(s):
    """返回 (带年份的日期, 只有月日的日期)。"""
    s = 整理(s)
    全 = [f"{int(a):04d}-{int(b):02d}-{int(c):02d}" for a, b, c in re.findall(r"(\d{4})[年\-/.](\d{1,2})[月\-/.](\d{1,2})", s)]
    return 全, [f"{int(b):02d}-{int(c):02d}" for b, c in re.findall(r"(\d{1,2})月(\d{1,2})[日号]", s)]


def 时刻(s):
    """找出文字里的钟点，如 14:00、14—16时、下午2点到4点、三点半，统一成 HH:MM。"""
    s = re.sub(_数字 + r"[-—–~～至到](?=" + _数字 + r"[时点])", r"\1时至", 整理(s))
    出, 午 = [], ""
    for m in re.finditer(r"(上午|下午|晚上|中午|凌晨)|" + _数字 + r"(?::(\d{2})|[时点](?:(半)|(\d{1,2})分?)?)", s):
        if m[1]:
            午 = m[1]
            continue
        时, 分 = _转数(m[2]), 30 if m[4] else int(m[3] or m[5] or 0)
        if 午 in ("下午", "晚上") and 时 < 12 or 午 == "中午" and 时 < 6:
            时 += 12
        if 0 <= 时 <= 24 and 分 < 60:
            出.append(f"{时:02d}:{分:02d}")
    return 出


def 比例(s):
    s = 整理(s)
    出 = [float(x) / 100 for x in re.findall(r"(\d+(?:\.\d+)?)%", s)]
    出 += [_转数(x) / 10 for x in re.findall(r"([一二两三四五六七八九\d])成", s)]
    出 += [_转数(b) / _转数(a) for a, b in re.findall(r"([二三四五六七八九十])分之([一二两三四五六七八九])", s)]
    return 出 + ([0.5] if "一半" in s or "半数" in s else [])


_功率 = {"万千瓦": 10000, "万kw": 10000, "千瓦": 1, "kw": 1, "兆瓦": 1000, "mw": 1000}
_电量 = {"千瓦时": 1, "kwh": 1, "度": 1, "兆瓦时": 0.001, "mwh": 0.001}


def _简(s):
    return re.sub(r"[·•()*]", "", 整理(s).lower())


def _认单价(单位):
    m = re.fullmatch(r"元(?:/|每)(.+)", _简(单位))
    return _电量.get(m[1]) if m else None


def 补单位(单位, 引文):
    """单价的单位只写了“元”时，按引文里唯一的“每千瓦时”“/kWh”补全；引文里没有或不止一种，就不补。"""
    量 = set(re.findall(r"(?:/|每)(万?(?:千瓦时|kwh|兆瓦时|mwh|度))", _简(引文)))
    return f"元/{量.pop()}" if _简(单位 or "") == "元" and len(量) == 1 else 单位


def 换算(值, 单位, 种类):
    """换成kW或元/kWh。单位不认识时返回None。"""
    k = _功率.get(_简(单位)) if 种类 == "功率" else _认单价(单位)
    return None if k is None else round(float(值) * k, 6)


def 单位对得上(值, 单位, 引文, 种类):
    """单位和原文是不是一个意思。kW和千瓦、元/kWh和每千瓦时……元，都算一致；千瓦和万千瓦不算。"""
    引 = _简(引文)
    if 种类 == "单价":
        量 = re.findall(r"(?:/|每)(万?)(千瓦时|kwh|兆瓦时|mwh|度)", 引)
        return "元" in 引 and "万元" not in 引 and bool(量) and all(not 万 and _电量[u] == _认单价(单位) for 万, u in 量)
    k, 式 = _功率.get(_简(单位)), r"(万千瓦|万kw|千瓦|kw|兆瓦|mw)(?!时|h)"
    紧跟 = {_功率[u] for x, u in re.findall(r"(\d+(?:\.\d+)?)" + 式, 引.replace(",", "")) if float(x) == float(值)}
    return k is not None and (紧跟 or {_功率[u] for u in re.findall(式, 引)}) == {k}
