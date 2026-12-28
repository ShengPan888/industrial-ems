"""调度运行入口：不经过网页和大模型，直接算一次默认算例。"""
from ..core.contracts import 现场限制, 邀约
from ..core.errors import 输入有误
from ..inference.dispatch import 计算方案


def 读限制(各项):
    """["15=0", "14=120"] → 15:00—16:00 不能削减，14:00—15:00 最多削减 120 kW。"""
    try:
        return 现场限制({int(k): float(v) for k, v in (x.split("=") for x in 各项)}, "命令行输入")
    except ValueError:
        raise 输入有误("生产限制应写成 小时=最多削减kW，例如 15=0") from None


def 运行调度(限制=(), 做日内=True, **邀约项):
    return 计算方案(邀约(**邀约项), 读限制(限制), 做日内)


def 摘要(r):
    """把结果写成几行文字。"""
    行 = [f"{x['小时']}:00—{x['小时'] + 1}:00  基线 {x['基线负荷']:.2f} kW  可削减 {x['可削减功率']:.2f} kW" + (f"  {x['原因']}" if x["原因"] else "") for x in r["能力"]["逐时"]]
    if not r["可以参与"]:
        return "\n".join(行 + [r["说明"]])
    p, x = r["日前"], r.get("执行")
    行.append(f"日前预计：响应收益 {p['预计响应收益']:.1f} 元（补偿 {p['预计响应补偿']:.1f}，费用节约 {p['预计费用节约']:.1f}），减排 {p['预计减排']:.1f} kg CO₂")
    if x:
        行.append(f"日内执行：响应收益 {x['响应收益']:.1f} 元（补偿 {x['响应补偿']:.1f}，费用节约 {x['费用节约']:.1f}），减排 {x['减排']:.1f} kg CO₂")
    return "\n".join(行)
