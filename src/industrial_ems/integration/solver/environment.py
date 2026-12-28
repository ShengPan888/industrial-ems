"""Gurobi 环境。"""
import gurobipy as gp

_环境 = None


def 取环境():
    """全程共用一个Gurobi环境，间隙和容差统一在这里设置。"""
    global _环境
    if _环境 is None:
        _环境 = gp.Env(params={"OutputFlag": 0})
        for k, v in dict(MIPGap=0, MIPGapAbs=1e-7, FeasibilityTol=1e-9, OptimalityTol=1e-9,
                         IntFeasTol=1e-9, Threads=1).items():
            _环境.setParam(k, v)
    return _环境
