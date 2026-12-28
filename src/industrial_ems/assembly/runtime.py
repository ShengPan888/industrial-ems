"""预测运行入口：输出某一天或某个起报时刻的光伏、负荷预测。"""
import pandas as pd

from ..inference.forecasting import 光伏模型, 负荷模型


def 运行预测(时间):
    """只给日期：次日 24 小时日前预测。给到时刻：未来 4 h 日内预测。返回一张表，单位 kW。"""
    名 = "intraday" if ":" in 时间 else "day_ahead"
    return pd.DataFrame({"光伏_kW": getattr(光伏模型, 名)(时间), "负荷_kW": getattr(负荷模型, 名)(时间)}).rename_axis("时段起点")
