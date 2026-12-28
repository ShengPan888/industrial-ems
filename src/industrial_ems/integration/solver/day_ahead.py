"""求解日前优化。24个时段、Δt=1 h；取Δt=0.25 h、96个时段时用于“事先知道全天数据”的检查。"""
import gurobipy as gp
import numpy as np
from gurobipy import GRB

from ...domains.dispatch.formulation import 建日前
from ...domains.dispatch.objective import 储能电量和, 补用电距离
from .environment import 取环境


def 解日前(光伏, 负荷, 购电价, P, DR上限=None, dt=1.0, 设备=None):
    """第一步求最低费用；第二步在费用不变的前提下，让全天储能电量之和最大。两种场景同一规则。
    有动辅设备时再加第三步：前两步不变，补用电尽量靠近响应时段。"""
    n = len(负荷)
    m = gp.Model(env=取环境())
    v, F = 建日前(m, 光伏, 负荷, 购电价, P, DR上限, dt, 设备)
    m.setObjective(F, GRB.MINIMIZE)
    m.optimize()
    状态1 = m.Status
    if 状态1 != GRB.OPTIMAL:
        raise RuntimeError(f"日前第一步未达到最优，状态码{状态1}")
    F最低 = m.ObjVal
    m.addConstr(F <= F最低 + 1e-6)
    m.setObjective(储能电量和(v, n), GRB.MAXIMIZE)
    m.optimize()
    状态2 = m.Status
    if 状态2 != GRB.OPTIMAL:
        raise RuntimeError(f"日前第二步未达到最优，状态码{状态2}")
    if 设备 and any(x["补用电系数"] for x in 设备):
        m.addConstr(储能电量和(v, n) >= m.ObjVal - 1e-6)
        m.setObjective(补用电距离(v, n, [i for i in range(n) if DR上限[i] > 0]), GRB.MINIMIZE)
        m.optimize()
        if m.Status != GRB.OPTIMAL:
            raise RuntimeError(f"日前第三步未达到最优，状态码{m.Status}")
    取 = lambda k, j=n: np.array([v[k][i].X for i in range(j)])
    r = {k: 取(k) for k in ("b", "s", "ch", "dis", "r")}
    r.update(E=取("E", n + 1), C=v["C"].getValue(), F=F最低, 状态=(状态1, 状态2), dt=dt,
             变量数=m.NumVars, 约束数=m.NumConstrs)
    r["求解状态"] = "最优"                                    # 走到这里，每一步都已确认 Gurobi 返回最优，否则前面已经报错
    r["设备"] = [dict(名称=x["名称"], 削减=[rd[i].X for i in range(n)], 补用电=[a[i].X for i in range(n)]) for x, rd, a in zip(设备 or [], v["rd"], v["a"])]
    r["a"] = np.sum([x["补用电"] for x in r["设备"]], axis=0) if 设备 else np.zeros(n)
    r["G"] = r["b"] - r["s"]
    return r


def 储能计划可变范围(光伏, 负荷, 购电价, P, DR上限, 解, 固定电量和):
    """检查等费用解：费用不变时，各时段储能净充电功率最多能变动多少。固定电量和=True时再加上统一选择规则。"""
    n = len(负荷)
    m = gp.Model(env=取环境())
    v, F = 建日前(m, 光伏, 负荷, 购电价, P, DR上限)
    m.addConstr(F <= 解["F"] + 1e-6)
    if 固定电量和:
        m.addConstr(储能电量和(v, n) >= 解["E"][1:].sum() - 1e-4)
    宽 = []
    for i in range(n):
        w = []
        for 向 in (GRB.MAXIMIZE, GRB.MINIMIZE):
            m.setObjective(v["ch"][i] - v["dis"][i], 向)
            m.optimize()
            assert m.Status == GRB.OPTIMAL
            w.append(m.ObjVal)
        宽.append(w[0] - w[1])
    return np.array(宽)
