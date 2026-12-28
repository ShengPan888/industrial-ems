"""约束条件。"""


def 加公共约束(m, v, n, P, dt, E初):
    """购电与上网互斥、充电与放电互斥、储能电量递推。"""
    m.addConstr(v["E"][0] == E初)
    for i in range(n):
        m.addConstr(v["b"][i] <= P["M"] * v["x"][i])                     # 购电、上网不同时
        m.addConstr(v["s"][i] <= P["上网上限"] * (1 - v["x"][i]))
        m.addConstr(v["ch"][i] <= P["储能功率"] * v["y"][i])             # 充电、放电不同时
        m.addConstr(v["dis"][i] <= P["储能功率"] * (1 - v["y"][i]))
        m.addConstr(v["E"][i + 1] == v["E"][i] + (P["eta"] * v["ch"][i] - v["dis"][i] / P["eta"]) * dt)


def 加日前功率平衡(m, v, n, 光伏, 负荷):
    for i in range(n):
        m.addConstr(float(光伏[i]) + v["b"][i] + v["dis"][i]
                    == float(负荷[i]) - v["r"][i] + sum(a[i] for a in v["a"]) + v["ch"][i] + v["s"][i])


def 加动辅设备(m, v, n, 设备, dt):
    """园区削减功率等于各设备之和；每台设备少用的电，按补用电系数在允许的时段补回来。"""
    for i in range(n):
        m.addConstr(v["r"][i] == sum(rd[i] for rd in v["rd"]))
    for x, rd, a in zip(设备, v["rd"], v["a"]):
        m.addConstr(sum(a[i] for i in range(n)) * dt == x["补用电系数"] * sum(rd[i] for i in range(n)) * dt)


def 加滚动功率平衡(m, v, n, 光伏预测, 负荷预测, G参考):
    """日内功率平衡，以及并网点净功率偏离日前计划的绝对值。负荷预测已按批准的设备方案调整。"""
    for i in range(n):
        m.addConstr(float(光伏预测[i]) + v["b"][i] + v["dis"][i]
                    == float(负荷预测[i]) + v["ch"][i] + v["s"][i])
        m.addConstr(v["u"][i] >= v["b"][i] - v["s"][i] - float(G参考[i]))
        m.addConstr(v["u"][i] >= float(G参考[i]) - v["b"][i] + v["s"][i])


def 加末端电量(m, v, n, E末):
    """储能电量必须回到给定值。"""
    m.addConstr(v["E"][n] == E末)


def 加末端偏差(m, v, n, E末参考):
    """w = |窗口末端电量 - 日前计划|。"""
    w = m.addVar(lb=0)
    m.addConstr(w >= v["E"][n] - E末参考)
    m.addConstr(w >= E末参考 - v["E"][n])
    return w
