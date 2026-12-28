"""园区配置：名称、设备参数、电价、需求响应默认值、日历。

默认读取包内的 config/example_park.toml；环境变量 INDUSTRIAL_EMS_CONFIG 可以指定别的文件。
"""
import os
import tomllib
from datetime import date, timedelta
from pathlib import Path

配置文件 = Path(os.environ.get("INDUSTRIAL_EMS_CONFIG") or Path(__file__).resolve().parents[2] / "config" / "example_park.toml")
配置 = tomllib.loads(配置文件.read_text(encoding="utf-8"))

园区名 = 配置["园区"]["名称"]
光伏容量 = float(配置["光伏"]["交流侧容量_kW"])
节假日 = [tuple(x) for x in 配置["日历"]["放假"]]
调休上班 = set(配置["日历"]["调休上班"])
动辅设备 = 配置["动辅设备"]
监视 = 配置["监视"]


def 模型参数():
    """优化模型用到的参数。功率 kW，电量 kWh，价格 元/kWh。"""
    储, 响, 滚 = 配置["储能"], 配置["需求响应"], 配置["日内滚动"]
    容 = float(储["额定容量_kWh"])
    return dict(储能功率=float(储["额定功率_kW"]), 储能容量=容, eta=float(储["往返效率"]) ** 0.5,
                E下=容 * 储["电量下限比例"], E上=容 * 储["电量上限比例"], E0=容 * 储["日初日末比例"],
                上网上限=光伏容量, M=float(配置["购电"]["购电功率上限_kW"]), c损耗=float(储["损耗费用_元每kWh"]),
                c上网=float(配置["电价"]["上网_元每kWh"]), 碳因子=float(配置["碳排放"]["电力排放因子_kg每kWh"]),
                DR下限=float(响["削减功率下限_kW"]), 邀约上限=float(响["邀约上限_kW"]),
                c补偿=float(响["补偿单价_元每kWh"]), lamP=float(滚["计划偏差系数"]), lamE=float(滚["末端电量系数"]),
                窗口=int(滚["窗口步数"]), 响应时段=(14, 15))


def 分时电价():
    """返回 24 个小时的购电价和时段类型。"""
    类, 价 = 配置["电价"]["时段类型"], 配置["电价"]["价格_元每kWh"]
    if len(类) != 24:
        raise ValueError("分时电价的时段类型应为24个")
    return [float(价[x]) for x in 类], list(类)


def 是节假日(日):
    return any(a <= 日 <= b for a, b in 节假日)


def 是工作日(日):
    """周一至周五且不放假，或调休上班的周末。日期写成 YYYY-MM-DD。"""
    return 日 in 调休上班 or (date.fromisoformat(日).weekday() < 5 and not 是节假日(日))


def 基线参考日(响应日, 数=None):
    """响应日之前最近的若干个工作日，由远到近。"""
    数, d, 出 = 数 or int(配置["需求响应"]["基线参考日数"]), date.fromisoformat(响应日), []
    while len(出) < 数:
        d -= timedelta(days=1)
        if 是工作日(d.isoformat()):
            出.append(d.isoformat())
    return 出[::-1]
