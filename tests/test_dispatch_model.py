"""优化和结算的正确性：不依赖回归基准，用手算、约束检查和另一个求解器核对。"""
import numpy as np
import pytest
from scipy.optimize import Bounds, LinearConstraint, milp

from industrial_ems.core.contracts import 现场限制, 邀约
from industrial_ems.core.errors import 输入有误
from industrial_ems.domains.load.flexibility import 设备能力
from industrial_ems.domains.dispatch.replay import 价格系数, 能碳指标, 响应补偿, 运行结算
from industrial_ems.inference.dispatch import 计算方案, 评估能力
from industrial_ems.inference.forecasting import 数据
from industrial_ems.integration.solver import 解日前


@pytest.fixture(scope="module")
def 算例():
    D = 数据()
    return D, D.取日("2026-09-24")


def test_day_ahead_matches_independent_solver(算例):
    """用 scipy 自带的 HiGHS 重写一遍日前模型（含动辅设备），最低费用应和 Gurobi 相同。"""
    D, d = 算例
    P, n, 上 = D.参数, 24, np.zeros(24)
    能力 = 评估能力()
    设备 = 能力["设备"]
    for x in 能力["逐时"]:
        上[x["小时"]] = x["可削减功率"]
    甲 = 解日前(d["光伏短期"], d["负荷短期"], d["价"], P, 上, 设备=设备)

    # 变量依次为 b s ch dis E x y r，再加每台设备的削减 d0… 和补用电 a0…
    段 = {k: slice(i * n, (i + 1) * n) for i, k in enumerate(["b", "s", "ch", "dis", "E", "x", "y", "r", *(f"{k}{j}" for k in "da" for j in range(len(设备)))])}
    N, I, O = len(段) * n, np.eye(n), np.zeros((n, n))
    行 = lambda **k: np.hstack([k.get(v, O) for v in 段])
    c = np.zeros(N)
    c[段["b"]], c[段["s"]], c[段["ch"]], c[段["dis"]], c[段["r"]] = d["价"], -P["c上网"], P["c损耗"], P["c损耗"], -P["c补偿"]
    平, 净 = 行(b=I, dis=I, r=I, ch=-I, s=-I, **{f"a{j}": -I for j in range(len(设备))}), d["负荷短期"] - d["光伏短期"]
    移 = I - np.eye(n, k=-1)
    初 = np.r_[P["E0"], np.zeros(n - 1)]
    约 = [LinearConstraint(平, 净, 净), LinearConstraint(行(E=移, ch=-P["eta"] * I, dis=I / P["eta"]), 初, 初),
         LinearConstraint(行(b=I, x=-P["M"] * I), -np.inf, 0), LinearConstraint(行(s=I, x=P["上网上限"] * I), -np.inf, P["上网上限"]),
         LinearConstraint(行(ch=I, y=-P["储能功率"] * I), -np.inf, 0), LinearConstraint(行(dis=I, y=P["储能功率"] * I), -np.inf, P["储能功率"]),
         LinearConstraint(行(r=-I, **{f"d{j}": I for j in range(len(设备))}), 0, 0)]
    for j, x in enumerate(设备):
        一 = np.ones((1, n))
        约.append(LinearConstraint(np.hstack([{f"a{j}": 一, f"d{j}": -x["补用电系数"] * 一}.get(k, 0 * 一) for k in 段]), 0, 0))
    下界, 上界 = np.zeros(N), np.full(N, 1.0)
    for k, v in dict(b=P["M"], s=P["上网上限"], ch=P["储能功率"], dis=P["储能功率"], E=P["E上"], r=上).items():
        上界[段[k]] = v
    for j, x in enumerate(设备):
        上界[段[f"d{j}"]], 上界[段[f"a{j}"]] = np.where(上 > 0, x["上限"], 0), x["补上限"]
    下界[段["E"]] = P["E下"]
    下界[段["r"]] = np.where(上 > 0, P["DR下限"], 0)
    下界[段["E"]][-1] = 上界[段["E"]][-1] = P["E0"]
    整 = np.zeros(N)
    整[段["x"]] = 整[段["y"]] = 1
    乙 = milp(c, constraints=约, integrality=整, bounds=Bounds(下界, 上界), options=dict(mip_rel_gap=0))
    assert 乙.success and 甲["F"] == pytest.approx(乙.fun, abs=1e-3)


@pytest.mark.parametrize("限制", [{}, {15: 0}, {14: 120, 15: 110}])
def test_plan_respects_physical_limits(算例, 限制):
    D, d = 算例
    P, r = D.参数, 计算方案(限制=现场限制(限制))
    x, p = r["执行"]["曲线"], r["日前"]
    E, ch, dis = (np.array(x[k]) for k in ("储能电量", "充电", "放电"))
    assert E.min() >= P["E下"] - 1e-3 and E.max() <= P["E上"] + 1e-3 and abs(E[-1] - P["E0"]) < 1e-3
    assert max(ch.max(), dis.max()) <= P["储能功率"] + 1e-6 and np.minimum(ch, dis).max() < 1e-4
    assert np.allclose(np.diff(E), (P["eta"] * ch - dis / P["eta"]) / 4, atol=1e-6)
    平 = d["光伏"] + np.array(x["购电"]) + dis - (d["负荷"] - np.array(x["削减"]) + np.array(x["补用电"])) - ch - np.array(x["上网"])
    assert np.abs(平).max() < 0.01
    for t, v in p["协议响应量"].items():
        assert v <= 限制.get(t, 1e9) + 1e-6 and P["DR下限"] - 1e-6 <= v <= P["邀约上限"] + 1e-6


def test_auxiliary_devices():
    """设备之和等于园区削减功率；补用电量足够，且只在允许的小时；停用的设备不动。"""
    r = 计算方案(限制=现场限制({}, "", {15: ["照明及其他"]}), 做日内=False)
    能, p = {x["名称"]: x for x in r["能力"]["设备"]}, r["日前"]
    减 = np.array([x["削减"] for x in p["设备"]])
    assert np.allclose(减.sum(axis=0), p["曲线"]["削减"], atol=1e-6)
    for x in p["设备"]:
        c = 能[x["名称"]]
        assert np.all(np.array(x["削减"]) <= np.array(c["上限"]) + 1e-6) and np.all(np.array(x["补用电"]) <= np.array(c["补上限"]) + 1e-6)
        assert sum(x["补用电"]) == pytest.approx(c["补用电系数"] * sum(x["削减"]), abs=1e-6)
    assert 能["照明及其他"]["上限"][15] == 0 and 能["照明及其他"]["上限"][14] > 0
    assert p["补用电量"] > 0 and p["预计费用节约"] < 计算方案(做日内=False)["日前"]["预计响应补偿"]


def test_capability_shrinks_when_payback_does_not_fit():
    """补用电没有地方放时，可削减能力要按比例缩小，不能先答应再补不回来。"""
    设 = {"水泵": dict(可削减比例=0.5, 补用电系数=1.0, 补用电方式="提前", 补用电小时=1, 补用电上限比例=0.25, 做法="")}
    x = 设备能力({"水泵": np.full(24, 100.0)}, 设, 邀约(), {})[0]
    assert x["上限"][14:16] == [12.5, 12.5] and x["补上限"][13] == 25.0       # 想减 2×50，前 1 h 只能多用 25


def test_settlement_by_hand():
    """两个时段的小例子，数字可以心算。"""
    P = dict(E0=500.0, eta=1.0, c上网=0.4, c损耗=0.1, 碳因子=0.5, c补偿=4.0, 响应时段=(0,))
    日 = dict(负荷=np.array([1000.0, 1000, 100, 100]), 光伏=np.array([0.0, 0, 500, 500]), 价15=np.full(4, 1.0))
    r = 运行结算(日, np.array([0.0, 0, 200, 200]), np.zeros(4), np.array([100.0, 100, 0, 0]), np.array([900.0]), P)
    assert (r["购电量"], r["上网电量"], r["充电量"]) == (450.0, 100.0, 100.0)          # 900×0.5 h；200×0.5 h；200×0.5 h
    assert r["费用"] == pytest.approx(450 * 1 - 100 * 0.4 + 100 * 0.1) and r["碳排放"] == 225.0
    x = 响应补偿(dict(负荷=np.full(4, 950.0)), [100.0], [1000.0], P)[0]                # 原本低 50，又削减 100
    assert (x["实际响应"], x["计费电量"], x["补偿_基线"]) == (150.0, 100.0, 400.0)


def test_energy_carbon_metrics_by_hand():
    assert 能碳指标(200.0, 120.0, 100.0, 20.0) == dict(绿电占比=40.0, 光伏消纳率=80.0)
    assert 能碳指标(0.0, 0.0, 0.0, 0.0) == dict(绿电占比=None, 光伏消纳率=None)


def test_price_factor():
    assert [价格系数(x) for x in (0.49, 0.5, 0.8, 0.81, 1.2)] == [0.0, 0.6, 0.6, 1.0, 1.0]


def test_invalid_inputs():
    for y, 限 in [(邀约(开始=16, 结束=14), {}), (邀约(补偿单价=-1.0), {}), (邀约(), {18: 0}), (邀约(), {15: -5})]:
        with pytest.raises(输入有误):
            计算方案(y, 现场限制(限))
