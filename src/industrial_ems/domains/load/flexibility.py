"""柔性评估：响应时段内每个小时最多能削减多少。逐台设备评估，再相加。"""
from ...core.contracts import 要数字
from ...core.errors import 输入有误


def 设备能力(分项基线, 设定, y, 停用):
    """每台动辅设备逐小时最多能少用多少、允许在哪些小时补用电。
    补不回来的部分不能算进可削减能力：补用电的空间不够时，按比例缩小。"""
    时段, 出 = range(y.开始, y.结束), []
    for 名, c in 设定.items():
        基 = [float(v) for v in 分项基线[名]]
        上 = [基[t] * c["可削减比例"] if t in 时段 and 名 not in 停用.get(t, ()) else 0.0 for t in range(24)]
        窗 = range(y.开始 - c["补用电小时"], y.开始) if c["补用电方式"] == "提前" else range(y.结束, y.结束 + c["补用电小时"])
        补上 = [基[t] * c["补用电上限比例"] if t in 窗 else 0.0 for t in range(24)]
        需 = sum(上) * c["补用电系数"]
        比 = min(1.0, sum(补上) / 需) if 需 > 0 else 1.0
        出.append(dict(名称=名, 做法=c["做法"], 补用电系数=float(c["补用电系数"]), 补用电方式=c["补用电方式"], 基线=基, 上限=[v * 比 for v in 上], 补上限=补上))
    return 出


def 可削减功率(基线, 分项基线, 设定, 参考日, y, 限制):
    """可削减功率 = min(各动辅设备可削减之和, 邀约上限)，再用现场限制收紧。
    现场限制只能让上限变小，不能变大。达不到功率下限的小时不参与。"""
    时段 = range(y.开始, y.结束)
    for t, v in 限制.最大削减.items():
        if t not in 时段:
            raise 输入有误(f"生产限制里的{t}点不在响应时段内")
        if 要数字(v, f"{t}点的最大削减功率") < 0:
            raise 输入有误(f"{t}点的最大削减功率不能为负")
    for t, 名单 in 限制.停用.items():
        if t not in 时段 or not set(名单) <= set(设定):
            raise 输入有误(f"{t}点的设备限制有误")
    设备, 逐时 = 设备能力(分项基线, 设定, y, 限制.停用), []
    for t in 时段:
        能力 = sum(x["上限"][t] for x in 设备)
        模型上限 = min(能力, float(y.功率上限))
        采用 = min(模型上限, float(限制.最大削减[t])) if t in 限制.最大削减 else 模型上限
        参与 = 采用 > 0 and 采用 >= y.功率下限
        逐时.append(dict(小时=t, 基线负荷=float(基线[t]), 可中断能力=能力, 现场最多削减=限制.最大削减.get(t),
                       可削减功率=采用 if 参与 else 0.0, 参与=参与,
                       原因="" if 参与 else ("不能削减" if 采用 == 0 else f"最多能削减{采用:.1f} kW") + f"，低于邀约下限{y.功率下限:g} kW"))
    return dict(可以参与=any(x["参与"] for x in 逐时), 逐时=逐时, 参考日=list(参考日), 设备=设备)
