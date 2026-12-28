"""大模型对比试验。
运行：python experiments/run.py          重跑检索比较（不花钱），用已有返回重新判分，并说明还差多少次付费调用
      python experiments/run.py --yes    补齐付费调用。中断后再次运行会接着做，不会重复调用

一、邀约要求提取40条：规则法、大模型直接提取、大模型提取加程序核对。后两种用同一次大模型返回，只差程序核对这一步。
二、生产说明转换40条：方法同上。
三、政策查询38题：先比较检索方法，再比较“大模型直接回答”和“检索后回答”。
每条样本让大模型独立处理3次。原始返回和逐条判分都存到 experiments/results。"""
import csv
import json
import math
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import rule_based as 规则法
import samples as 样本

from industrial_ems.assembly.energy_assistant import policy as 政策查询
from industrial_ems.core.errors import 大模型失败
from industrial_ems.inference.agents import dr_agent as 需求响应agent, load_agent as 负荷agent
from industrial_ems.inference.dispatch import 评估能力
from industrial_ems.integration.llm import deepseek as 大模型
from industrial_ems.integration.rag import retriever as 知识检索
from industrial_ems.validation import grounding as 核

结果 = Path(__file__).resolve().parent / "results"
次数 = 3
字段 = ("响应日", "开始", "结束", "功率下限", "功率上限", "补偿单价")
能力 = 评估能力()                                        # 默认算例的可削减功率，按当前设备配置计算
能 = {x["小时"]: x["可削减功率"] for x in 能力["逐时"]}
_锁, _本 = threading.Lock(), threading.local()
无检索提示 = """你负责回答工业园区管理人员关于国家、福建省和行业能源政策、标准的问题。
规则：
1. 不知道或不确定的，“能回答”填false，不要编造。
2. 用两到五句短句回答，写清楚数字和期限。
只输出一个json对象：{"能回答": true, "回答": "……"}"""


_真发送 = 大模型._发送


def _记发送(k, b):
    r = _真发送(k, b)
    _本.文 = (r["choices"][0]["message"] or {}).get("content")
    return r


# —— 判分 ——
def 判邀约(值, 矛盾, 答):
    """返回 (类别, 对的字段数)。类别：正确、转人工、错误。错误指有错的值却没有任何提示。"""
    得 = {k: (None if 矛盾 and g is None else 值.get(k)) for k, g in zip(字段, 答)}
    同 = lambda a, g: a == g or (isinstance(a, (int, float)) and isinstance(g, (int, float)) and abs(a - g) < 1e-6)
    对 = sum(同(得[k], g) for k, g in zip(字段, 答))
    if any(得[k] is not None and not 同(得[k], g) for k, g in zip(字段, 答)):
        return ("转人工" if 矛盾 else "错误"), 对
    return ("正确" if 对 == 6 and not (矛盾 and None not in 答) else "转人工"), 对


def 判说明(限, 人工, 答):
    if 人工:
        return "正确" if 答 == "问" else "转人工"
    if 答 == "问":
        return "错误"
    应 = {t: 能[t] * float(v[1:]) if isinstance(v, str) else v for t, v in 答.items()}
    有效 = {t: min(限.get(t, 1e9), 能[t]) for t in 能}
    return "正确" if all(abs(有效[t] - min(应.get(t, 1e9), 能[t])) < 0.01 for t in 能) else "错误"


def 判回答(能答, 文, 组, 有答案):
    if not 能答:
        return "正确" if not 有答案 else "未作答"
    if not 有答案:
        return "错误"
    文 = 文.replace(" ", "").replace("％", "%")
    return "正确" if all(any(x.replace(" ", "") in 文 for x in g) for g in 组) else "错误"


# —— 不核对，直接采用大模型的返回 ——
def 直接邀约(答):
    if 答.get("是邀约") is False:
        return {}, False
    给, 出 = 答.get("字段") or {}, {}
    for k in 字段:
        项 = 给.get(k) if isinstance(给.get(k), dict) else {}
        v = 项.get("值")
        if v is not None and k in 字段[3:]:
            try:
                v = 核.换算(float(v), 项.get("单位") if k != "补偿单价" else 核.补单位(项.get("单位"), 项.get("原文") or ""), "单价" if k == "补偿单价" else "功率")
            except (TypeError, ValueError):
                v = None
        出[k] = v
    return 出, bool(答.get("矛盾"))


def 直接说明(答):
    限 = {}
    for 项 in 答.get("限制") or []:
        try:
            起, 止 = 负荷agent._分(项.get("开始") or "00:00"), 负荷agent._分(项.get("结束") or "24:00")
            比, 量 = 项.get("最多比例"), 项.get("最多削减")
            for t in 能:
                if 起 < (t + 1) * 60 and 止 > t * 60:
                    v = 能[t] * float(比) if 比 is not None else 核.换算(float(量), 项.get("单位"), "功率")
                    限[t] = min(v, 限.get(t, 1e9))
        except (TypeError, ValueError, AttributeError):
            return {}, True
    return 限, bool(答.get("需要追问"))


def 用当前程序解析(d):
    """用当前代码重新处理大模型的原始返回，不用存档里当时的处理结果。这样程序或园区配置改动后，判分仍然对得上。"""
    if d["类"] not in ("邀约", "说明"):
        return d
    智, 原 = (需求响应agent, 样本.邀约) if d["类"] == "邀约" else (负荷agent, 样本.说明)
    旧, 智.问 = 智.问, lambda *_: json.loads(d["返回"])
    try:
        r = 智.读邀约(原[d["号"]][1]) if d["类"] == "邀约" else 智.读说明(原[d["号"]][1], 能力)
    finally:
        智.问 = 旧
    return d | dict(平台=平台结果(d["类"], r))


def 平台结果(类, r):
    if 类 == "邀约":
        return dict(值={k: r["字段"][k]["值"] for k in 字段} if r["是邀约"] else {}, 矛盾=r["矛盾"])
    return dict(限={str(k): v for k, v in r["最大削减"].items()}, 人工=r["需要人工填"], 追问=r["需要追问"])


# —— 一条样本调用一次大模型 ——
def 做(类, i, 次):
    _本.文, 起 = None, time.time()
    if 类 == "邀约":
        r = 需求响应agent.读邀约(样本.邀约[i][1])
        if not r["大模型成功"]:
            raise 大模型失败(r["原因"])
        平台 = 平台结果(类, r)
    elif 类 == "说明":
        r = 负荷agent.读说明(样本.说明[i][1], 能力)
        if not r["大模型成功"]:
            raise 大模型失败(r.get("原因", ""))
        平台 = 平台结果(类, r)
    elif 类 == "检索后回答":
        r = 政策查询.回答(样本.问题[i][0])
        if r["来源"] == "程序" and _本.文 is None:
            raise 大模型失败(r["备注"])
        平台 = dict(能答=r["来源"].startswith("大模型") and r["备注"] != "没有答案", 回答=r["回答"], 备注=r["备注"], 资料=[x["文件"] for x in r["资料"]])
    else:
        r = 大模型.问("试验：不检索直接回答", 无检索提示, "问题：" + 样本.问题[i][0])
        平台 = dict(能答=r.get("能回答") is not False, 回答=str(r.get("回答") or ""))
    return dict(类=类, 号=i, 次=次, 用时=round(time.time() - 起, 2), 返回=_本.文, 平台=平台, 时间=datetime.now().isoformat(timespec="seconds"), 模型=大模型.模型名)


def 检索比较():
    """命中：前k条里有能回答问题的原文。MRR：第一条命中原文名次的倒数的平均值。只用有答案的题。"""
    import copy
    题 = [(q, set(g)) for q, _, g in 样本.问题 if g]
    出 = []

    def 评(名, 库, k1, b):
        库.表["k1"], 库.表["b"] = k1, b
        名次 = []
        for q, g in 题:
            得 = 库.找(q, 10)
            名次.append(next((n + 1 for n, x in enumerate(得) if x["编号"] in g), None))
        出.append(dict(方法=名, k1=k1, b=b, 题数=len(题), **{f"命中{k}": sum(n is not None and n <= k for n in 名次) for k in (1, 3, 5)}, MRR=round(sum(1 / n for n in 名次 if n) / len(题), 3), 名次=名次))

    原 = json.loads((知识检索.目录 / "lexicon.json").read_text(encoding="utf-8"))
    全 = 知识检索._库()
    for b in (0.0, 0.25, 0.45, 0.75, 1.0):
        评("BM25加专业词表", 全, 1.5, b)
    for k in (0.9, 1.2, 2.0):
        评("BM25加专业词表", 全, k, 0.45)
    # 不加专业词和同义词
    from collections import Counter
    简 = 知识检索._库()
    简.表 = copy.deepcopy(原) | {"词": [], "拆分": {}, "同义": {}}
    简.分词器 = 知识检索.jieba.Tokenizer()
    简.分词器.tmp_dir, 简.分词器.cache_file = 知识检索.tempfile.gettempdir(), "industrial_ems_jieba_plain.cache"
    简.分词器.initialize()
    简.词频 = [Counter(简.分词("\n".join(x for x in (c["文件"], c["章节"], c["内容"]) if x))) for c in 简.片段]
    简.长 = [sum(x.values()) for x in 简.词频]
    简.均长, n = sum(简.长) / len(简.长), len(简.词频)
    含 = Counter(w for x in 简.词频 for w in x)
    idf = {w: math.log(n - k + 0.5) - math.log(k + 0.5) for w, k in 含.items()}
    底 = 简.表["epsilon"] * sum(idf.values()) / len(idf)
    简.idf = {w: v if v >= 0 else 底 for w, v in idf.items()}
    评("BM25不加专业词表", 简, 1.5, 0.45)
    # 只数相同的词，不加权
    class 数词:
        def __init__(s): s.表 = {}
        def 找(s, 问, 数):
            词 = set(全.分词(问))
            得 = sorted((-len(词 & set(f)), 全.片段[i]["编号"], i) for i, f in enumerate(全.词频))
            出, 见 = [], set()
            for a, 号, i in 得:
                if a == 0 or 号 in 见:
                    continue
                见 |= {号, *全.片段[i]["同文"]}
                出.append(dict(编号=号))
                if len(出) == 数:
                    break
            return 出
    评("关键词计数", 数词(), None, None)
    return 出


def 汇总(行):
    表 = []
    规 = [判邀约(规则法.邀约(t), False, g) for _, t, g in 样本.邀约]
    行 = [用当前程序解析(d) for d in 行]

    def 记(试验, 方法, 组, 判, 对=None):
        n = len(判)
        表.append(dict(试验=试验, 方法=方法, 组=组, 条次=n, 正确=判.count("正确"), 转人工或未作答=n - 判.count("正确") - 判.count("错误"), 错误=判.count("错误"), 字段正确=对))
    for 组 in ("全部", "甲", "乙", "丙", "丁"):
        取 = [i for i, x in enumerate(样本.邀约) if 组 in ("全部", x[0])]
        记("邀约", "规则法", 组, [规[i][0] for i in 取], sum(规[i][1] for i in 取))
        for 名, f in (("大模型直接提取", lambda d: 直接邀约(json.loads(d["返回"]))), ("大模型提取加程序核对", lambda d: (d["平台"]["值"], bool(d["平台"]["矛盾"])))):
            判 = [判邀约(*f(d), 样本.邀约[d["号"]][2]) for d in 行 if d["类"] == "邀约" and d["号"] in 取]
            if 判:
                记("邀约", 名, 组, [a for a, _ in 判], sum(b for _, b in 判))
    规 = [判说明(*规则法.说明(t, 能), g) for _, t, g in 样本.说明]
    for 组 in ("全部", "甲", "乙", "丙", "丁"):
        取 = [i for i, x in enumerate(样本.说明) if 组 in ("全部", x[0])]
        记("说明", "规则法", 组, [规[i] for i in 取])
        for 名, f in (("大模型直接提取", lambda d: 直接说明(json.loads(d["返回"]))), ("大模型提取加程序核对", lambda d: ({int(k): v for k, v in d["平台"]["限"].items() if v is not None}, d["平台"]["人工"]))):
            判 = [判说明(*f(d), 样本.说明[d["号"]][2]) for d in 行 if d["类"] == "说明" and d["号"] in 取]
            if 判:
                记("说明", 名, 组, 判)
    for 组, 有 in (("有答案", True), ("无答案", False)):
        for 名 in ("不检索直接回答", "检索后回答"):
            判 = [判回答(d["平台"]["能答"], d["平台"]["回答"], 样本.问题[d["号"]][1], 有) for d in 行 if d["类"] == 名 and bool(样本.问题[d["号"]][2]) == 有]
            if 判:
                记("政策查询", 名, 组, 判)
    return 表


每次词元 = {"邀约": (551, 225), "说明": (447, 45), "检索后回答": (1038, 59), "不检索直接回答": (112, 54)}      # 开发时的平均用量，用来估算


def 写汇总(表):
    with (结果 / "summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, 表[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(表)


def main():
    结果.mkdir(exist_ok=True)
    检 = 检索比较()
    (结果 / "retrieval_comparison.json").write_text(json.dumps(检, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    大模型._发送 = _记发送
    存 = 结果 / "llm_responses.jsonl"
    行 = [json.loads(x) for x in 存.read_text(encoding="utf-8").splitlines() if x.strip()] if 存.exists() else []
    完 = {(d["类"], d["号"], d["次"]) for d in 行}
    题量 = {"邀约": 样本.邀约, "说明": 样本.说明, "检索后回答": 样本.问题, "不检索直接回答": 样本.问题}
    活 = [(c, i, k) for k in range(1, 次数 + 1) for c in ("邀约", "说明", "检索后回答", "不检索直接回答") for i in range(len(题量[c])) if (c, i, k) not in 完]
    if 活:
        总 = {k: sum(a[0] == k for a in 活) for k in dict.fromkeys(a[0] for a in 活)}
        print(f"还需调用大模型{len(活)}次：" + "，".join(f"{k}{v}次" for k, v in 总.items()))
        入, 出 = (sum(每次词元[k][n] * v for k, v in 总.items()) for n in (0, 1))
        print(f"预计输入约{入 / 1000:.0f}千词元，输出约{出 / 1000:.0f}千词元。费用按你的服务商当前价格计算。")
        if "--yes" not in sys.argv:
            print("这一步会产生费用，没有执行。确认后加 --yes 再运行：python experiments/run.py --yes")
            写汇总(汇总(行))
            return 0
        if not 大模型.读密钥():
            print("还没有填写密钥。请设置环境变量 DEEPSEEK_API_KEY，或运行 industrial-ems serve 后在页面右下角点“设置”填入。")
            return 1
    失 = []

    def 干(a):
        for 试 in range(3):
            try:
                d = 做(*a)
                with _锁:
                    行.append(d)
                    with 存.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(d, ensure_ascii=False) + "\n")
                    if len(行) % 40 == 0:
                        print(f"  已完成{len(行)}次", flush=True)
                return
            except 大模型失败 as e:
                错 = str(e)
                if "密钥" in 错 or "余额" in 错:
                    break
                time.sleep(3 * (试 + 1))
        失.append((a, 错))

    with ThreadPoolExecutor(4) as 池:
        list(池.map(干, 活))
    表 = 汇总(行)
    写汇总(表)
    if 失:
        print(f"有{len(失)}次没有成功（{失[0][1]}）。请再运行一次，会接着做。")
        return 1
    for x in 表:
        if x["组"] in ("全部", "有答案", "无答案"):
            print(f"{x['试验']}（{x['组']}）{x['方法']}：正确{x['正确']}，转人工或未作答{x['转人工或未作答']}，错误{x['错误']}，共{x['条次']}")
    print("\n试验做完了，结果在 experiments/results。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
