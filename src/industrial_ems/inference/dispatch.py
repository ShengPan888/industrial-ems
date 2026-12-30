"""调度服务：把一份邀约和现场限制，变成优化计算，再把结果整理好。

这里不写任何模型公式：公式在 domains/dispatch，求解在 integration/solver，
预测来自 inference/forecasting，结果检查在 validation。
"""
from copy import copy
from dataclasses import asdict
from functools import lru_cache
from threading import RLock
from time import perf_counter

import numpy as np

from ..core.contracts import 现场限制, 邀约
from ..domains.dispatch.replay import 能碳指标, 响应补偿, 运行结算
from ..core.project.settings import 动辅设备
from ..domains.load import 可削减功率
from ..integration.project import 数据
from ..integration.solver import 滚动优化, 窗口计划, 解日前
from ..validation.invitation import 检查邀约
from ..validation.plan_checks import 检查方案
from .forecasting import 当天数据


def 评估能力(y=None, 限制=None):
    """每个响应小时最多能削减多少。"""
    y = y or 邀约()
    检查邀约(y)
    D = 数据()
    return 可削减功率(D.基线, D.分项基线, 动辅设备, D.参考日, y, 限制 or 现场限制())


def _x4(a):
    return np.repeat(a, 4)


def _日前(d, P, 上限, 设备=None):
    起 = perf_counter()
    r = 解日前(d["光伏短期"], d["负荷短期"], d["价"], P, 上限, 设备=设备)
    r["耗时"] = perf_counter() - 起                          # 建模加Gurobi求解的实际用时
    r["购电量"], r["碳排放"] = float(r["b"].sum()), float(r["b"].sum() * P["碳因子"])
    return r


def _日内(d, 计划, P):
    g = 滚动优化(d["光伏超短期"], d["负荷超短期"], d["价15"], 计划, P)
    r = 运行结算(d, g["ch"], g["dis"], _x4(计划["r"]), 计划["G"], P, _x4(计划["a"]))
    if set(g["状态"]) != {2} or g["同时充放"] > 1e-4:
        raise RuntimeError("日内滚动优化有求解未达到最优，结果不能用")
    return r


@lru_cache(maxsize=8)
def 不参与(日, 做日内):
    """场景1与邀约无关，只算一次。"""
    D, d = 数据(), 当天数据(日)
    a = _日前(d, D.参数, None)
    return a, (_日内(d, a, D.参数) if 做日内 else None)


def _汇总(r, d):
    出 = {k: float(r[k]) for k in ("费用", "购电费", "上网收入", "损耗费", "购电量", "上网电量", "充电量", "放电量", "偏差电量", "碳排放")}
    return {**出, **能碳指标((d["负荷"] - r["DR"] + r["补"]).sum() / 4, 出["购电量"], d["光伏"].sum() / 4, 出["上网电量"])}


def 计算方案(y=None, 限制=None, 做日内=True):
    """完整计算一次。做日内=False时只算日前，供人工确认前使用；日内在批准之后再算。"""
    y, 限制 = y or 邀约(), 限制 or 现场限制()
    能力 = 评估能力(y, 限制)
    结果 = dict(邀约=asdict(y), 现场限制=asdict(限制), 能力=能力, 可以参与=能力["可以参与"])
    if not 能力["可以参与"]:
        结果["说明"] = "可削减功率达不到邀约下限，建议不参与"
        return 结果

    D, d = 数据(), 当天数据(y.响应日)
    上限, 小时 = np.zeros(24), []
    for x in 能力["逐时"]:
        if x["参与"]:
            上限[x["小时"]] = x["可削减功率"]
            小时.append(x["小时"])
    P = copy(D.参数)
    P.update(DR下限=float(y.功率下限), 邀约上限=float(y.功率上限), c补偿=float(y.补偿单价), 响应时段=tuple(小时))

    甲, 甲运行 = 不参与(y.响应日, 做日内)
    乙 = _日前(d, P, 上限, 能力["设备"])
    削减 = {t: float(乙["r"][t]) for t in 小时}
    电量 = sum(削减.values())
    节约, 补偿 = float(甲["C"] - 乙["C"]), 电量 * y.补偿单价
    结果["日前"] = dict(
        协议响应量=削减, 削减电量=电量, 预计费用节约=节约, 预计响应补偿=补偿, 预计响应收益=节约 + 补偿,
        预计少购电量=甲["购电量"] - 乙["购电量"], 预计减排=甲["碳排放"] - 乙["碳排放"],
        设备=乙["设备"], 补用电量=float(乙["a"].sum()), 预计费用_不参与=float(甲["C"]), 预计费用_参与=float(乙["C"]), 求解状态=乙["求解状态"], 耗时=甲["耗时"] + 乙["耗时"],      # 不参与、参与各解一次
        曲线={k: 乙[v].tolist() for k, v in dict(购电="b", 上网="s", 充电="ch", 放电="dis", 削减="r", 补用电="a", 储能电量="E").items()},
        曲线_不参与={k: 甲[v].tolist() for k, v in dict(购电="b", 上网="s", 充电="ch", 放电="dis", 储能电量="E").items()})
    if not 做日内:
        return 结果

    乙运行 = _日内(d, 乙, P)
    行 = 响应补偿(d, 乙["r"], D.基线, P)
    补 = float(sum(x["补偿_基线"] for x in 行))
    节 = 甲运行["费用"] - 乙运行["费用"]
    结果["执行"] = dict(
        不参与=_汇总(甲运行, d), 参与=_汇总(乙运行, d), 费用节约=节, 响应补偿=补, 响应收益=节 + 补,
        少购电量=甲运行["购电量"] - 乙运行["购电量"], 减排=甲运行["碳排放"] - 乙运行["碳排放"],
        逐时结算=[{k: (v if isinstance(v, str) else float(v)) for k, v in x.items()} for x in 行],
        曲线={k: 乙运行[v].tolist() for k, v in dict(购电="购", 上网="售", 充电="ch", 放电="dis", 削减="DR", 补用电="补", 储能电量="E").items()},
        曲线_不参与={k: 甲运行[v].tolist() for k, v in dict(购电="购", 上网="售", 充电="ch", 放电="dis", 储能电量="E").items()})
    结果["检查"] = 检查方案(d, 乙, 乙运行, P, 能力["设备"])
    return 结果


_求解锁 = RLock()             # Gurobi 环境全程共用，不能同时求解


@lru_cache(maxsize=512)
def _窗口(日, G, r, E, q, 当前电量, 光伏, 负荷):
    d, P = 数据().取日(日), 数据().参数
    n = min(P["窗口"], 96 - q)
    G15, DR = _x4(np.array(G)), _x4(np.array(r))
    参考 = np.interp(np.arange(97) / 4, np.arange(25), E)
    pv, ld = np.array(光伏[:n]), np.array(负荷[:n]) - DR[q:q + n]
    with _求解锁:
        计 = 窗口计划(pv, ld, d["价15"][q:q + n], G15[q:q + n], 参考[q + n], q + n == 96, 当前电量, P, P["lamP"], P["lamE"])
    return dict(起点=q, 点数=n, 光伏=pv.tolist(), 负荷=ld.tolist(), **计)


def 滚动窗口(日, 计划, q, 当前电量, 光伏, 负荷):
    """第q个15 min起报的那一次滚动优化，返回它给出的未来4 h计划（接近24:00时变短）。计划为24点的日前计划曲线，光伏、负荷为这一次起报的16步预测。"""
    if not 0 <= q < 96:
        return None
    G = tuple(float(a - b) for a, b in zip(计划["购电"], 计划["上网"]))
    净减 = tuple(float(a) - float(b) for a, b in zip(计划.get("削减") or [0] * 24, 计划.get("补用电") or [0] * 24))
    return _窗口(日, G, 净减, tuple(map(float, 计划["储能电量"])), q, float(当前电量), tuple(map(float, 光伏)), tuple(map(float, 负荷)))
