"""目标函数。"""

eps = 1e-7      # 费用相同时的选择规则：储能电量大者优先。方向=-1 仅用于检验反向规则
# 注意：Gurobi 默认的 OptimalityTol=1e-6 比 eps 大，会让这条规则失效，所以 integration/solver/environment.py 里收紧到 1e-9


def 运行费用(v, n, 购电价, P, dt):
    """购电费 - 上网收入 + 储能损耗费。"""
    return sum((购电价[i] * v["b"][i] - P["c上网"] * v["s"][i]
                + P["c损耗"] * (v["ch"][i] + v["dis"][i])) * dt for i in range(n))


def 日前目标(v, n, P, dt):
    """运行费用 - 响应补偿。"""
    return v["C"] - sum(P["c补偿"] * v["r"][i] * dt for i in range(n))


def 储能电量和(v, n):
    return sum(v["E"][i] for i in range(1, n + 1))


def 补用电距离(v, n, 时段):
    """补用电离响应时段有多远。费用和储能都分不出高下时，选离得近的，保证结果唯一。"""
    距 = [min(abs(i - t) for t in 时段) for i in range(n)]
    return sum(距[i] * a[i] for a in v["a"] for i in range(n))


def 滚动目标(v, n, dt, lamP, 方向):
    """运行费用 + 计划偏差惩罚 - 极小的储能电量奖励（只用来打破平局）。"""
    return v["C"] + lamP * dt * v["u"].sum() - 方向 * eps * 储能电量和(v, n)
