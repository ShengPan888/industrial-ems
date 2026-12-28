"""决策变量。日前（24 个 1 h 时段）和日内窗口（最多 16 个 15 min 时段）共用。"""
import numpy as np


def 加公共变量(m, n, P):
    """b购电 s上网 ch充电 dis放电 E储能电量 x购电状态 y充电状态。"""
    return dict(b=m.addVars(n, lb=0, ub=P["M"]), s=m.addVars(n, lb=0, ub=P["上网上限"]),
                ch=m.addVars(n, lb=0, ub=P["储能功率"]), dis=m.addVars(n, lb=0, ub=P["储能功率"]),
                E=m.addVars(n + 1, lb=P["E下"], ub=P["E上"]),
                x=m.addVars(n, vtype="B"), y=m.addVars(n, vtype="B"))


def 加削减变量(m, n, P, DR上限=None):
    """r 需求响应削减功率。上限为 0 的小时不参与；参与的小时不低于邀约下限。"""
    上 = np.zeros(n) if DR上限 is None else np.asarray(DR上限, float)
    return m.addVars(n, lb=[P["DR下限"] if u > 0 else 0.0 for u in 上], ub=上.tolist())


def 加设备变量(m, n, 设备, DR上限):
    """rd 各动辅设备的削减功率；a 各设备在响应前后多用的功率。"""
    rd = [m.addVars(n, lb=0, ub=[x["上限"][i] if DR上限[i] > 0 else 0.0 for i in range(n)]) for x in 设备]
    a = [m.addVars(n, lb=0, ub=x["补上限"]) for x in 设备]
    return rd, a


def 加偏差变量(m, n):
    """u = |并网点净功率 - 日前计划|。"""
    return m.addVars(n, lb=0)
