"""预测服务：调用光伏、负荷预测模型，并和运行数据、电价合成一天的源荷数据。只取数和换算，不下结论。"""
from functools import lru_cache

from ..core.ports import 预测模型
from ..core.project.clock import 算例日
from ..integration.models import load, pv
from ..integration.project import 数据

光伏模型: 预测模型 = pv
负荷模型: 预测模型 = load


@lru_cache(maxsize=8)
def 四种预测(日):
    """光伏短期、负荷短期各24点；光伏、负荷超短期各96×16（第q行为第q次起报）。"""
    r = dict(光伏短期=光伏模型.day_ahead(日), 负荷短期=负荷模型.day_ahead(日),
             光伏超短期=光伏模型.intraday_day(日), 负荷超短期=负荷模型.intraday_day(日))
    r = {k: v.to_numpy(float) for k, v in r.items()}
    for v in r.values():
        v.setflags(write=False)            # 防止别处不小心改动
    return r


def 模型信息():
    return dict(光伏=光伏模型.info(), 负荷=负荷模型.info())


def 当天数据(日):
    """运行数据和电价来自算例数据，四种预测由预测模型现场算出。"""
    return {**数据().取日(日), **四种预测(日)}


def 源荷曲线(日=算例日):
    d = 当天数据(日)
    表 = lambda a: [float(x) for x in a]
    return dict(
        日期=日, 工况=d["工况"], 光伏缺测点数=d["光伏缺测点数"],
        日前=dict(光伏预测=表(d["光伏短期"]), 负荷预测=表(d["负荷短期"]), 购电价=表(d["价"])),
        日内=dict(光伏出力=表(d["光伏"]), 模拟负荷=表(d["负荷"]),
                提前15分钟光伏预测=表(d["光伏超短期"][:, 0]), 提前15分钟负荷预测=表(d["负荷超短期"][:, 0])),
        合计=dict(光伏预测=float(d["光伏短期"].sum()), 负荷预测=float(d["负荷短期"].sum()),
                光伏出力=float(d["光伏"].sum() / 4), 模拟负荷=float(d["负荷"].sum() / 4)),
        说明="负荷是模拟负荷，光伏、负荷和气象均为合成数据")


def 日内滚动预测(起报刻钟, 日=算例日):
    """第“起报刻钟”次（0—95）起报时，未来4 h的预测，共16步；接近24:00时不足16步。"""
    if not (isinstance(起报刻钟, int) and 0 <= 起报刻钟 < 96):
        raise ValueError("起报刻钟应为0—95")
    d, n = 当天数据(日), min(16, 96 - 起报刻钟)
    return dict(光伏=d["光伏超短期"][起报刻钟, :n].tolist(), 负荷=d["负荷超短期"][起报刻钟, :n].tolist())
