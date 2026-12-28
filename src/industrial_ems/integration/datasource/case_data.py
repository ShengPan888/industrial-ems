"""算例数据：读入 assets 里的 CSV，核对版本，按天整理成模型需要的数组。时间戳一律为时段起点，功率单位kW。"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ...core.project.clock import 算例日
from ...core.project.settings import 分时电价, 基线参考日, 模型参数
from ...domains.dispatch.baseline import 基线负荷

数据目录 = Path(__file__).resolve().parent / "assets"


class 数据包:
    """运行数据和四种预测。预测是用仓库里的模型预先算好的，用来和现场预测互相核对。"""

    def __init__(self, 根=数据目录):
        读 = lambda f: pd.read_csv(Path(根) / f, index_col=0, parse_dates=True)
        self.光伏短期, self.负荷短期 = (读(f"{k}_day_ahead.csv").iloc[:, 0] for k in ("pv", "load"))
        self.光伏超短期, self.负荷超短期 = (读(f"{k}_intraday.csv") for k in ("pv", "load"))      # 每行一次起报，16 步
        实 = 读("actual_quarter.csv")
        self.光伏15, self.负荷15, self.停产 = 实["pv_kw"], 实["load_kw"], 实["stopped"]
        self.负荷1h = 读("load_hourly.csv")["load_kw"]
        self.分项15 = 读("load_parts_quarter.csv")                        # 各条生产线和动辅设备，相加等于负荷15
        self.参考值 = json.loads((Path(根) / "reference.json").read_text(encoding="utf-8"))
        self.参数, (价, self.电价类型) = 模型参数(), 分时电价()
        self.电价 = np.array(价)
        self.参考日 = 基线参考日(算例日)
        self.基线 = 基线负荷([self.负荷1h.loc[d].to_numpy(float) for d in self.参考日])      # 24个小时
        时 = self.分项15.resample("h").mean()
        self.分项基线 = {k: 基线负荷([时.loc[d, k].to_numpy(float) for d in self.参考日]) for k in 时.columns}

    def 取日(self, 日):
        pv, 停 = self.光伏15.loc[日].to_numpy(float), self.停产.loc[日].to_numpy(bool)
        return dict(日=日, 价=self.电价, 价15=np.repeat(self.电价, 4),
                    光伏短期=self.光伏短期.loc[日].to_numpy(float), 负荷短期=self.负荷短期.loc[日].to_numpy(float),
                    光伏超短期=self.光伏超短期.loc[日].to_numpy(float), 负荷超短期=self.负荷超短期.loc[日].to_numpy(float),
                    光伏=np.nan_to_num(pv, nan=0.0), 负荷=self.负荷15.loc[日].to_numpy(float),
                    光伏缺测点数=int(np.isnan(pv).sum()), 含停产=bool(停.any()), 工况="停产" if 停.all() else "部分停产" if 停.any() else "正常生产")

    def 取分项(self, 日):
        return {k: v.to_numpy(float) for k, v in self.分项15.loc[日].items()}

    def 摘要(self):
        """几个能代表整份数据的数字。training/build_assets.py 用它生成 reference.json。"""
        日 = 算例日
        return {"全年用电量/kWh": self.负荷1h.sum(), "算例日负荷/kWh": self.负荷15[日].sum() / 4, "算例日负荷日前预测/kWh": self.负荷短期[日].sum(),
                "算例日光伏发电量/kWh": self.光伏15[日].sum() / 4, "算例日光伏日前预测/kWh": self.光伏短期[日].sum(),
                "14—15时基线负荷/kW": self.基线[14], "15—16时基线负荷/kW": self.基线[15]}

    def 核对(self):
        """返回和 reference.json 对不上的项目。"""
        return [k for k, v in self.摘要().items() if abs(v - self.参考值[k]) > 0.01]
