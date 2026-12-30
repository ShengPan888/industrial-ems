"""指标注册表：每个指标只有一个编号、一个口径、一个取数位置。页面以外要用数字的地方（能源助手）都从这里取。
编号沿用原工程的注册表；原表267项，多数是旧数据的检查项，这里只留平台用得到的。带“新”的是原表没有的。"""
from ..core.contracts import 方案已出
from ..core.project.clock import 日终, 预测发布

# 编号, 名称, 单位, 小数位, 口径, 取数
_每阶段 = [
    ("load.consumption.energy_kwh", "园区用电量", "kWh", 1, "模拟负荷，已扣除需求响应削减量", lambda g: g["能流"]["园区用电"]),
    ("pv.profile.energy_kwh", "光伏发电量", "kWh", 1, "当天15 min光伏出力之和", lambda g: g["能流"]["光伏发电"]),
    ("dispatch.grid_purchase_kwh", "购电量", "kWh", 1, "从电网购入的电量", lambda g: g["能流"]["电网购电"]),
    ("dispatch.grid_export_kwh", "上网电量", "kWh", 1, "光伏余电送入电网的电量", lambda g: g["能流"]["余电上网"]),
    ("dispatch.battery_charge_kwh", "储能充电量", "kWh", 1, "全天充电量", lambda g: g["能流"]["储能充电"]),
    ("dispatch.battery_discharge_kwh", "储能放电量", "kWh", 1, "全天放电量", lambda g: g["能流"]["储能放电"]),
    ("dispatch.terminal_soc_kwh", "日末储能电量", "kWh", 1, "24:00的储能电量", lambda g: g["日末电量"]),
    ("dispatch.grid_purchase_cost_yuan", "购电费", "元", 1, "购电量×分时电价", lambda g: g["费用"]["购电费"]),
    ("dispatch.grid_export_revenue_yuan", "上网收入", "元", 1, "上网电量×上网电价", lambda g: g["费用"]["上网收入"]),
    ("dispatch.battery_throughput_cost_yuan", "储能损耗费", "元", 1, "充放电量之和×单位损耗费用", lambda g: g["费用"]["储能损耗费"]),
    ("dispatch.comprehensive_cost_yuan", "运行费用", "元", 1, "购电费−上网收入+储能损耗费，不含响应补偿", lambda g: g["费用"]["运行费用"]),
    ("carbon.purchased_indirect_emissions", "购电间接碳排放", "kg CO₂", 1, "购电量×电力碳排放因子", lambda g: g["碳排放"]),
    ("新.carbon.green_share", "绿电占比", "%", 1, "（用电量−购电量）÷用电量", lambda g: g["绿电占比"]),
    ("新.carbon.pv_consumption", "光伏消纳率", "%", 1, "（光伏发电量−上网电量）÷光伏发电量", lambda g: g["光伏消纳率"]),
]
_当日 = [
    ("load.consumption.today_kwh", "当日累计用电量", "kWh", 1, "当天0:00到当前时刻", "用电量"),
    ("pv.profile.today_kwh", "当日累计光伏发电量", "kWh", 1, "当天0:00到当前时刻", "光伏发电量"),
    ("grid.today_purchase_kwh", "当日累计购电量", "kWh", 1, "当天0:00到当前时刻", "购电量"),
    ("load.now_kw", "当前负荷", "kW", 1, "最近一个15 min的平均功率", "当前负荷"),
    ("pv.now_kw", "当前光伏出力", "kW", 1, "最近一个15 min的平均功率", "当前光伏"),
    ("storage.now_kwh", "当前储能电量", "kWh", 1, "当前时刻", "储能电量"),
]
_预测 = [
    ("forecast.da.energy_kwh", "日前预测电量", "kWh", 1, "24小时预测值之和", lambda o: o["日前电量"]),
    ("forecast.da.peak_kw", "日前预测最大功率", "kW", 1, "24小时预测值的最大值", lambda o: o["日前峰值"]),
]
_误差 = [
    ("accuracy.da.mae", "日前预测MAE", "kW", 1, "单日24点，平均绝对误差", lambda o: o["日前精度"]["MAE"]),
    ("accuracy.da.rmse", "日前预测RMSE", "kW", 1, "单日24点，均方根误差", lambda o: o["日前精度"]["RMSE"]),
    ("accuracy.id.mae", "日内首步预测MAE", "kW", 1, "单日96点，平均绝对误差", lambda o: o["首步精度"]["MAE"]),
    ("accuracy.id.rmse", "日内首步预测RMSE", "kW", 1, "单日96点，均方根误差", lambda o: o["首步精度"]["RMSE"]),
]
_固定 = [
    ("新.storage.rated_power_kw", "储能额定功率", "kW", 0, "园区配置", lambda a: a["储能功率"]),
    ("新.storage.rated_energy_kwh", "储能额定容量", "kWh", 0, "园区配置", lambda a: a["储能容量"]),
    ("carbon.factor_kg_per_kwh", "电力碳排放因子", "kg/kWh", 4, "算例采用值", lambda a: a["碳因子"]),
    ("新.tariff.export", "上网电价", "元/kWh", 4, "算例采用值", lambda a: a["上网电价"]),
    ("新.load.annual_kwh", "全年用电量", "kWh", 0, "2025年11月2日至2026年11月1日的合成负荷", lambda a: a["全年用电量"]),
]
_逐时 = [
    ("dr.baseline.window_kw", "基线负荷", "kW", 2, "参考日同一时段模拟负荷的平均值", "基线负荷"),
    ("dr.flexibility.site_capability_kw", "可中断能力", "kW", 2, "制冷、空压、水泵、照明各自可削减功率之和", "可中断能力"),
    ("dr.assess.declarable_kw", "可削减功率", "kW", 2, "可中断能力、邀约上限、生产限制三者取最小", "可削减功率"),
]
_日前 = [
    ("dr.response.committed_energy_kwh", "协议响应电量", "kWh", 2, "各响应小时计划削减电量之和", "削减电量"),
    ("新.dr.plan.rebound_kwh", "响应前后补用电量", "kWh", 2, "提前蓄冷、补水和恢复气压多用的电，已计入运行费用", "补用电量"),
    ("新.dr.plan.compensation_yuan", "预计响应补偿", "元", 1, "协议响应电量×补偿单价", "预计响应补偿"),
    ("新.dr.plan.saving_yuan", "预计费用节约", "元", 1, "不参与与参与的预计运行费用之差", "预计费用节约"),
    ("新.dr.plan.benefit_yuan", "预计响应收益", "元", 1, "预计响应补偿+预计费用节约", "预计响应收益"),
    ("新.dr.plan.carbon_kg", "预计减排", "kg CO₂", 1, "预计少购电量×电力碳排放因子", "预计减排"),
]
_执行 = [
    ("dr.execution.economics.dr_subsidy_research_yuan", "执行后响应补偿", "元", 1, "实际响应量与协议响应量取较小值，再乘补偿单价", "响应补偿"),
    ("dr.execution.economics.delta_net_operating_cost_yuan", "执行后费用节约", "元", 1, "不参与与参与的运行费用之差", "费用节约"),
    ("新.dr.execution.benefit_yuan", "执行后响应收益", "元", 1, "执行后响应补偿+执行后费用节约", "响应收益"),
    ("新.dr.execution.purchase_kwh", "执行后少购电量", "kWh", 1, "不参与与参与的购电量之差", "少购电量"),
    ("dr.execution.carbon.delta", "执行后减排", "kg CO₂", 1, "执行后少购电量×电力碳排放因子", "减排"),
]


_进度 = [
    ("新.intraday.steps", "已完成滚动优化次数", "次", 0, "每15 min一次，全天96次", lambda x: x["点数"]),
    ("新.intraday.purchase_kwh", "实际购电量", "kWh", 1, "9月24日0:00到当前时刻", lambda x: x["实际"]["购电量"]),
    ("新.intraday.export_kwh", "实际上网电量", "kWh", 1, "9月24日0:00到当前时刻", lambda x: x["实际"]["上网电量"]),
    ("新.intraday.charge_kwh", "实际储能充电量", "kWh", 1, "9月24日0:00到当前时刻", lambda x: x["实际"]["充电量"]),
    ("新.intraday.discharge_kwh", "实际储能放电量", "kWh", 1, "9月24日0:00到当前时刻", lambda x: x["实际"]["放电量"]),
]
_偏差 = [
    ("dispatch.deviation_kwh", "并网点偏差电量", "kWh", 1, "实际并网功率与日前计划之差的绝对值累计", lambda x: x["偏差电量"]),
    ("新.deviation.pv_kwh", "光伏偏差电量", "kWh", 1, "实际光伏与日前预测之差的绝对值累计", lambda x: x["光伏偏差电量"]),
    ("新.deviation.load_kwh", "负荷偏差电量", "kWh", 1, "未扣削减量的负荷与日前预测之差的绝对值累计", lambda x: x["负荷偏差电量"]),
    ("新.deviation.cost_plan", "同期计划运行费用", "元", 1, "按日前计划，同一段时间的费用", lambda x: x["同期计划"]["运行费用"]),
    ("新.deviation.cost_real", "实际运行费用", "元", 1, "同一段时间的实际费用，不含响应补偿", lambda x: x["实际"]["运行费用"]),
    ("新.deviation.carbon_plan", "同期计划碳排放", "kg CO₂", 1, "计划购电量×电力碳排放因子", lambda x: x["同期计划"]["碳排放"]),
    ("新.deviation.carbon_real", "实际碳排放", "kg CO₂", 1, "实际购电量×电力碳排放因子", lambda x: x["实际"]["碳排放"]),
]
_监视 = [
    ("新.monitor.online_pct", "设备在线率", "%", 1, "没有连续缺数的设备数÷设备总数，信号为程序模拟", lambda m: m["质量"]["在线率"]),
    ("新.monitor.complete_pct", "数据完整率", "%", 1, "今日收到的读数个数÷应收个数", lambda m: m["质量"]["完整率"]),
    ("新.monitor.valid_pct", "遥测合格率", "%", 1, "总表与分表之和相差不超过2%的时刻占比", lambda m: m["质量"]["合格率"]),
    ("新.monitor.signal_pct", "遥信正确率", "%", 1, "运行状态与功率相符的次数占比", lambda m: m["质量"]["遥信正确率"]),
    ("新.balance.pv_self_use_pct", "当日光伏消纳率", "%", 1, "（光伏发电量−上网电量）÷光伏发电量", lambda m: m["平衡"]["光伏自用比例"]),
    ("新.balance.self_supply_pct", "当日绿电占比", "%", 1, "（用电量−购电量）÷用电量", lambda m: m["平衡"]["用电自给比例"]),
]
# 每组指标归哪个查询工具
_组 = {"历史运行": [_每阶段], "实时运行": [_当日], "运行监视": [_监视], "源荷预测": [_预测, _误差], "参数与电价": [_固定], "日内滚动优化": [_进度], "运行偏差": [_偏差], "需求响应": [_逐时, _日前, _执行]}


def 清单():
    return [dict(编号=x[0], 名称=x[1], 单位=x[2], 口径=x[4], 工具=k) for k, 组们 in _组.items() for 组 in 组们 for x in 组]


def 取值(案, 时刻, 面):
    """当前时刻能看到的全部指标，面为这个时刻的画面。还没发生的不给数，也不填0。"""
    出 = []
    归 = {x["编号"]: x["工具"] for x in 清单()}

    def 加(项, 值, 范围):
        if 值 is not None:
            出.append(dict(编号=项[0], 名称=项[1], 范围=范围, 值=f"{0 if abs(值) < 0.5 * 10 ** -项[3] else 值:.{项[3]}f}", 单位=项[2], 口径=项[4], 工具=归.get(项[0]) or "源荷预测"))
    for 日 in [面["昨日"]] + 面["更早"]:
        for 项 in _每阶段:
            加(项, 项[5](日), 日["名称"] + "全天")
    for 项 in _当日:
        加(项, 面["今日"][项[5]], f"{面['今日']['名称']}，截至{时刻[11:]}")
    if 面["监视"]["质量"]:
        for 项 in _监视:
            v = 项[5](面["监视"])
            加(项, None if v is None else v * 100, f"{面['今日']['名称']}，截至{时刻[11:]}")
    for k in ("光伏", "负荷"):
        for 项 in _预测 + (_误差 if 面["预测"]["状态"] == "完成" else []):
            加((项[0].replace(".", f".{'pv' if k == '光伏' else 'load'}.", 1), k + 项[1], *项[2:]), 项[5](面["预测"][k]), 面["预测"]["名称"])
    for 项 in _固定:
        加(项, 项[5](面["参数"]), "固定参数")
    for 类 in dict.fromkeys(面["电价"]["类型"]):
        出.append(dict(编号="新.tariff." + 类, 名称=f"{类}时段购电价", 范围="9月", 值=f"{面['电价']['价'][面['电价']['类型'].index(类)]:.4f}", 单位="元/kWh", 口径="分时电价", 工具="参数与电价"))
    if 案 and 案.get("初步方案") and 时刻 >= 预测发布:
        出了 = 方案已出(案)
        r = 案["方案"] if 出了 else 案["初步方案"]
        for x in r["能力"]["逐时"]:
            for 项 in _逐时:
                加(项, x[项[5]], f"9月24日{x['小时']}:00—{x['小时'] + 1}:00")
        for a, b in ([(案["初步方案"], "生产限制前的方案")] if r["现场限制"]["最大削减"] or r["现场限制"].get("停用") else []) + [(r, "9月24日日前方案")] if 出了 else []:
            if a["可以参与"]:
                for 项 in _日前:
                    加(项, a["日前"][项[5]], b)
    x = 面["调度"]["执行"]
    if x:
        for 项 in _进度 + _偏差:
            加(项, 项[5](x), "9月24日全天" if x["完成"] else f"9月24日截至{时刻[11:]}")
    if 案 and 案.get("结果") and 时刻 >= 日终:
        for 项 in _执行:
            加(项, 案["结果"]["执行"][项[5]], "9月24日执行后")
    return 出
