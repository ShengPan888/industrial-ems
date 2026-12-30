"""事后回放：用当天15 min运行数据，按同一套公式算并网点功率、费用、补偿、碳排放、偏差电量。"""
import numpy as np

dt = 0.25


def 运行结算(日数据, ch, dis, DR, 计划G, P, 补=0.0):
    """ch、dis、DR、补（补用电）为96点；计划G为24点的日前并网点净功率。"""
    G = 日数据["负荷"] - DR + 补 + ch - dis - 日数据["光伏"]
    购, 售 = np.maximum(G, 0), np.maximum(-G, 0)
    E = P["E0"] + np.concatenate([[0], np.cumsum((P["eta"] * ch - dis / P["eta"]) * dt)])
    r = dict(G=G, 购=购, 售=售, ch=ch, dis=dis, DR=DR, 补=np.broadcast_to(补, DR.shape).astype(float), E=E)
    r["购电费"] = float((日数据["价15"] * 购).sum() * dt)
    r["上网收入"] = float(P["c上网"] * 售.sum() * dt)
    r["损耗费"] = float(P["c损耗"] * (ch + dis).sum() * dt)
    r["费用"] = r["购电费"] - r["上网收入"] + r["损耗费"]
    r["购电量"], r["上网电量"] = float(购.sum() * dt), float(售.sum() * dt)
    r["充电量"], r["放电量"] = float(ch.sum() * dt), float(dis.sum() * dt)
    r["削减电量"] = float(DR.sum() * dt)
    r["偏差电量"] = float(np.abs(G - np.repeat(计划G, 4)).sum() * dt)
    r["碳排放"] = r["购电量"] * P["碳因子"]
    return r


def 能碳指标(用电量, 购电量, 发电量, 上网电量):
    """绿电占比 =（用电量−购电量）÷用电量；光伏消纳率 =（光伏发电量−上网电量）÷光伏发电量。单位 %，没有用电或发电时为 None。"""
    return dict(绿电占比=float((用电量 - 购电量) / 用电量 * 100) if 用电量 > 0 else None,
                光伏消纳率=float((发电量 - 上网电量) / 发电量 * 100) if 发电量 > 0 else None)


def 价格系数(比):
    """实际响应÷应邀响应：<50%为0；50%～80%为0.6；80%以上为1。"""
    return 0.0 if 比 < 0.5 else (0.6 if 比 <= 0.8 else 1.0)


def 响应补偿(日数据, 计划DR, 基线, P):
    """按小时结算。实际响应=基线-响应时负荷；超过协议响应量时按协议响应量结算。"""
    行 = []
    for t in P["响应时段"]:
        原负荷 = 日数据["负荷"][4 * t:4 * t + 4].mean()
        响应后 = 原负荷 - 计划DR[t]
        实际 = 基线[t] - 响应后
        应邀 = 计划DR[t]
        比 = 实际 / 应邀
        计费 = min(实际, 应邀)
        行.append(dict(时段=f"{t}:00—{t + 1}:00", 基线=基线[t], 原负荷=原负荷, 响应后负荷=响应后, 计划削减=应邀,
                       实际响应=实际, 比值=比, 系数=价格系数(比), 计费电量=计费,
                       补偿_基线=计费 * P["c补偿"] * 价格系数(比) * 1.0,      # 日前通知，速度系数为1
                       补偿_计划=应邀 * P["c补偿"]))
    return 行
