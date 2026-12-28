"""运行监视页的数据：把当天到现在为止的真实功率变成模拟信号，再只根据信号做诊断和统计。"""
import numpy as np

from ...core.contracts import 已同意参与
from ...core.project.clock import 加分, 点, 算例日
from ...core.project.settings import 动辅设备, 监视
from ...domains.monitoring import 自平衡, 诊断, 质量指标, 负荷感知
from ...integration.datasource.telemetry import 情景表, 采集
from ...integration.project import 数据

网关, 额定 = 监视["网关"], 监视["额定功率_kW"]
分表名 = lambda k: k + "电表"
提前 = 30                     # 故障从点选时刻往前 30 分钟算起，点了就能看到


def 分项功率(v, 案, 日, n):
    """当天前 n 个时段各条生产线和动辅设备的功率。响应日按批准的方案减去削减、加上补用电。"""
    出 = {k: x[:n].copy() for k, x in 数据().取分项(日).items()}
    if 日 == 算例日 and 已同意参与(案):
        for x in 案["方案"]["日前"]["设备"]:
            出[x["名称"]] += (np.repeat(x["补用电"], 4) - np.repeat(x["削减"], 4))[:n]
    return 出


def _画线(a, 上):
    """曲线用的读数：越限的不画；只缺一个点时沿用上一个读数，免得堆叠图出现假的下凹。"""
    a = np.where(np.abs(a) > 1.2 * 上, np.nan, a)
    for i in range(1, len(a) - 1):
        if np.isnan(a[i]) and not np.isnan(a[i + 1]):
            a[i] = a[i - 1]
    return [None if x != x else round(float(x), 2) for x in a]


def 监视页(v, 案, 时刻, 情景=("正常", "")):
    名, 起时 = 情景
    if 起时 and 起时 > 时刻:                                      # 换回了更早的办理记录
        名 = "正常"
    n, 日 = 点(时刻), 时刻[:10]
    c, 源 = v.运行(日), v.源荷(日)
    分 = 分项功率(v, 案, 日, n)
    真 = {"并网点电表": c["购电"] - c["上网"], "光伏逆变器": 源["光伏"], "储能变流器": c["放电"] - c["充电"], **{分表名(k): x for k, x in 分.items()}}
    起 = 0
    if 名 != "正常":
        早 = 加分(起时, -提前)
        起 = 点(早) if 早[:10] == 日 else 0
    号 = 采集(日, 真, 网关, 额定, 名, 起)
    for k, x in 号.items():
        x["额定"] = 额定[k]
        x["结论"], x["说明"] = 诊断(x["读数"], x["状态"], 额定[k])
    总 = 号["并网点电表"]["读数"] + 号["光伏逆变器"]["读数"] + 号["储能变流器"]["读数"]
    表 = {k: 号[分表名(k)]["读数"] for k in 分}
    坏 = {k for k in 分 if 号[分表名(k)]["结论"] in ("中断", "越限")}
    源坏 = any(号[k]["结论"] in ("中断", "越限") for k in ("并网点电表", "光伏逆变器", "储能变流器"))
    感, 推 = 负荷感知(表, 总 if not 源坏 else 总 * np.nan, 坏) if n else ({}, "")
    量 = lambda a: float(np.sum(a) / 4)
    用 = 源["负荷"] - c["削减"] + c["补用电"]
    净 = lambda a: [None if x != x else round(float(x), 2) for x in a]
    异 = [dict(设备=k, 结论=x["结论"], 说明=x["说明"]) for k, x in 号.items() if x["结论"] != "正常"]
    return dict(情景=名, 情景表=list(情景表), 点数=n, 质量=质量指标(号, 总, list(表.values()), 监视["总分表允许偏差"]) if n else None, 异常=异,
                网关=[dict(名称=g, 在线=any(号[k]["结论"] != "中断" for k in l), 设备=[dict(名称=k, 状态=next((s for s in reversed(号[k]["状态"]) if s), "—"), 结论=号[k]["结论"], 说明=号[k]["说明"],
                      功率=净(号[k]["读数"][-1:])[0] if n else None) for k in l]) for g, l in 网关.items()],
                感知=感, 推算=推, 分项曲线={k: _画线(x, 额定[分表名(k)]) for k, x in 表.items()},
                平衡=dict(自平衡(量(源["光伏"]), 量(c["上网"]), 量(用), 量(c["购电"])), 并网功率=float(真["并网点电表"][-1]) if n else None, 光伏自用=(源["光伏"] - c["上网"]).tolist(),
                        储能放电=c["放电"].tolist(), 购电=c["购电"].tolist(), 上网=c["上网"].tolist(), 用电=用.tolist()),
                不可信设备=[k for k in 动辅设备 if 号[分表名(k)]["结论"] != "正常"])
