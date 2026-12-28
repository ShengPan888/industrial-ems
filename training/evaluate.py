"""用平台自带的模型在测试集（2026-09-08 至 2026-11-01，55 天）上统一评价，并和简单方法对比。
运行：python training/evaluate.py       结果写入 training/metrics.json，README 和文档里的精度都取自这个文件"""
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
from industrial_ems.integration.models import load, pv      # noqa: E402


def 评(实, 预):
    好 = np.isfinite(实) & np.isfinite(预)
    a, e = 实[好], 预[好] - 实[好]
    return {"RMSE_kW": round(float(np.sqrt((e ** 2).mean())), 2), "MAE_kW": round(float(np.abs(e).mean()), 2), "R2": round(float(1 - (e ** 2).sum() / ((a - a.mean()) ** 2).sum()), 4)}


def main():
    日, 出 = pd.date_range("2026-09-08", "2026-11-01").strftime("%Y-%m-%d"), {}
    列 = {"光伏": ("pv_quarter.csv", "pv_kw", pv, 48), "负荷": ("load_quarter.csv", "load_kw", load, 48)}
    for 名, (文件, 键, 模型, 滞后) in 列.items():
        y = pd.read_csv(ROOT / "data" / 文件, index_col="timestamp", parse_dates=True)[键]
        时 = y.resample("h").mean()
        段 = slice(日[0], 日[-1])
        日前 = pd.concat([模型.day_ahead(d) for d in 日])
        出[f"{名}日前"] = {"模型": 评(时[段].to_numpy(), 日前.to_numpy()), "对照（48 h 前同一小时）": 评(时[段].to_numpy(), 时.shift(滞后)[段].to_numpy())}
        日内 = pd.concat([模型.intraday_day(d) for d in 日])
        T = y.index.get_indexer(日内.index)
        实 = np.column_stack([np.where(T + h < len(y), y.to_numpy()[np.minimum(T + h, len(y) - 1)], np.nan) for h in range(16)])
        持 = np.repeat(y.to_numpy()[T - 1][:, None], 16, axis=1)
        出[f"{名}日内"] = {f"提前 {15 * h} min": {"模型": 评(实[:, h - 1], 日内[h].to_numpy()), "对照（保持当前值）": 评(实[:, h - 1], 持[:, h - 1])} for h in (1, 4, 8, 16)}
        出[f"{名}日内"]["16 步合计"] = {"模型": 评(实.ravel(), 日内.to_numpy().ravel()), "对照（保持当前值）": 评(实.ravel(), 持.ravel())}
    出["环境"] = {"python": platform.python_version(), **{k: version(k) for k in ("numpy", "pandas", "torch", "lightgbm", "xgboost", "pvlib")}}
    (ROOT / "metrics.json").write_text(json.dumps(出, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(出, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
