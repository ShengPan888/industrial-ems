"""求解日内滚动优化。96个起报时刻，每次最多向前看16步，只执行第一步。"""
import gurobipy as gp
import numpy as np
from gurobipy import GRB

from ...domains.dispatch.formulation import 建滚动窗口
from .environment import 取环境

dt = 0.25


def _求解(光伏预测, 负荷预测, 价, G参考, E末参考, 到日末, E当前, P, lamP, lamE, 种子=0, 方向=1):
    m = gp.Model(env=取环境())
    m.Params.Seed = 种子
    v, 目标 = 建滚动窗口(m, 光伏预测, 负荷预测, 价, G参考, E末参考, 到日末, E当前, P, lamP, lamE, 方向, dt)
    m.setObjective(目标, GRB.MINIMIZE)
    m.optimize()
    if m.Status != GRB.OPTIMAL:
        raise RuntimeError(f"滚动优化未达到最优，状态码{m.Status}")
    return m, v


def 解窗口(*参, **选):
    """求解一个窗口。负荷预测已按批准的设备方案调整。返回第一步充、放电功率和求解状态。"""
    m, v = _求解(*参, **选)
    净 = v["ch"][0].X - v["dis"][0].X
    同时 = min(v["ch"][0].X, v["dis"][0].X)
    return max(净, 0.0), max(-净, 0.0), m.Status, 同时, m.NumVars, m.NumConstrs


def 窗口计划(光伏预测, 负荷预测, 价, G参考, E末参考, 到日末, E当前, P, lamP, lamE):
    """同一个窗口，返回它给出的全部未来计划，供页面展示。"""
    n = len(负荷预测)
    m, v = _求解(光伏预测, 负荷预测, 价, G参考, E末参考, 到日末, E当前, P, lamP, lamE)      # m 要留着，变量才能取值
    取 = lambda k, a=0, b=n: [float(v[k][i].X) for i in range(a, b)]
    return dict(求解状态="最优", 购电=取("b"), 上网=取("s"), 充电=取("ch"), 放电=取("dis"), 储能电量=取("E", 1, n + 1))


def 滚动优化(光伏预测阵, 负荷预测阵, 价15, 计划, P, lamP=None, lamE=None, 种子=0, 方向=1):
    """光伏预测阵、负荷预测阵：96×16，第q行为起报时刻q的预测。
    本函数的输入里没有当天的实际光伏和负荷，所以不可能用到未来数据；执行后的购电、上网在结算模块里算。"""
    lamP = P["lamP"] if lamP is None else lamP
    lamE = P["lamE"] if lamE is None else lamE
    G参考 = np.repeat(计划["G"], 4)
    DR = np.repeat(计划["r"] - 计划["a"], 4)          # 削减为正，补用电为负
    E参考 = np.interp(np.arange(97) / 4, np.arange(25), 计划["E"])      # 线性插值到15 min
    E = P["E0"]
    ch, dis, 状态, 同时, 规模 = np.zeros(96), np.zeros(96), [], 0.0, (0, 0)
    for q in range(96):
        n = min(P["窗口"], 96 - q)
        pv, ld = 光伏预测阵[q, :n], 负荷预测阵[q, :n] - DR[q:q + n]
        if np.isnan(pv).any() or np.isnan(ld).any():
            raise ValueError(f"第{q}次求解的预测有空值")
        ch[q], dis[q], st, t, nv, nc = 解窗口(pv, ld, 价15[q:q + n], G参考[q:q + n], E参考[q + n], q + n == 96,
                                         E, P, lamP, lamE, 种子, 方向)
        状态.append(st)
        同时 = max(同时, t)
        规模 = (max(规模[0], nv), max(规模[1], nc))
        E = E + (P["eta"] * ch[q] - dis[q] / P["eta"]) * dt
        E = min(max(E, P["E下"]), P["E上"])                            # 只消除1e-9量级的舍入误差
    return dict(ch=ch, dis=dis, 状态=状态, 同时充放=同时, 规模=规模)


def 预测阵_由序列(序列15):
    """把一条96点序列排成96×16的“第q行第h步”形式（用于备查3：短期预测、实际值作为输入）。"""
    a = np.full((96, 16), np.nan)
    for q in range(96):
        n = min(16, 96 - q)
        a[q, :n] = 序列15[q:q + n]
    return a
