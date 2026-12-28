"""把训练好的模型和生成的数据整理成平台运行所需的文件。
运行：python training/build_assets.py      在数据生成和四个模型训练完成之后运行

写入 src/industrial_ems/integration/ 下的 models/*/assets 和 datasource/assets。
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
包 = ROOT.parent / "src" / "industrial_ems" / "integration"
sys.path.insert(0, str(ROOT.parent / "src"))
gz = dict(index=False, compression=dict(method="gzip", mtime=0), lineterminator="\n")      # mtime=0：重复生成时文件不变


def 清空(目录):
    shutil.rmtree(目录, ignore_errors=True)
    目录.mkdir(parents=True)
    return 目录


def 写网络权重(来, 去):
    """把 PyTorch 的权重存成 numpy 格式，平台运行时就不需要 PyTorch。"""
    import torch
    ck = torch.load(来, map_location="cpu", weights_only=True)
    np.savez(去, feature_names=np.array(ck["feature_names"]), mean=ck["mean"].numpy(), scale=ck["scale"].numpy(),
             **{k: v.numpy() for k, v in ck["model_state"].items() if "num_batches" not in k})


def 写分项(目录):
    """各条生产线和动辅设备的 15 min 负荷，测试集 55 天。"""
    分 = pd.read_csv(ROOT / "data" / "load_parts_quarter.csv")
    分[分["timestamp"] >= "2026-09-08"].to_csv(目录 / "load_parts_quarter.csv", index=False, float_format="%.2f", lineterminator="\n")


def main():
    时, 刻, 负 = (pd.read_csv(ROOT / "data" / f) for f in ("weather_pv_hourly.csv", "pv_quarter.csv", "load_quarter.csv"))
    # ---- 预测模型
    A = 清空(包 / "models" / "pv" / "assets")
    时.to_csv(A / "hourly.csv.gz", **gz)
    刻[["timestamp", "clear_sky_wh"]].to_csv(A / "quarter.csv.gz", **gz)
    写网络权重(ROOT / "pv" / "day_ahead" / "model" / "best_model.pt", A / "cnn_lstm.npz")
    for f in [*(ROOT / "pv" / "intraday" / "model").glob("h*.txt"), ROOT / "pv" / "intraday" / "model" / "weights.json"]:
        shutil.copy(f, A)
    B = 清空(包 / "models" / "load" / "assets")
    小时 = 负.set_index(pd.to_datetime(负["timestamp"]))[["load_kw", "stopped"]].resample("h").mean()
    小时 = 小时.round({"load_kw": 4}).astype({"stopped": int}).rename_axis("timestamp").reset_index()
    小时.to_csv(B / "hourly.csv.gz", **gz)
    负.to_csv(B / "quarter.csv.gz", **gz)
    for f in (ROOT / "load" / "model").glob("*.json"):
        if "params" not in f.name:
            shutil.copy(f, B / f.name.replace("intraday_", "ultra_").replace("day_ahead", "short"))

    # ---- 算例数据：测试集 55 天的实际值和预测，以及全年小时负荷
    from industrial_ems.integration.datasource.case_data import 数据包, 数据目录
    from industrial_ems.integration.models import load, pv
    C, 日 = 清空(数据目录), pd.date_range("2026-09-08", "2026-11-01").strftime("%Y-%m-%d")
    存 = lambda d, f, n: d.to_csv(C / f, float_format=f"%.{n}f", lineterminator="\n", index_label="timestamp", date_format="%Y-%m-%d %H:%M:%S")
    存(pd.concat([pv.day_ahead(d) for d in 日]), "pv_day_ahead.csv", 2)
    存(pd.concat([load.day_ahead(d) for d in 日]), "load_day_ahead.csv", 3)
    存(pd.concat([pv.intraday_day(d) for d in 日]), "pv_intraday.csv", 2)
    存(pd.concat([load.intraday_day(d) for d in 日]), "load_intraday.csv", 3)
    实 = pd.DataFrame({"pv_kw": 刻["pv_kw"].to_numpy(), "load_kw": 负["load_kw"].to_numpy(), "stopped": 负["stopped"].to_numpy()}, index=pd.to_datetime(刻["timestamp"]))
    存(实[实.index >= 日[0]], "actual_quarter.csv", 2)
    写分项(C)
    存(小时.set_index("timestamp")[["load_kw"]], "load_hourly.csv", 4)
    (C / "reference.json").write_text("{}", encoding="utf-8")
    值 = {k: round(float(v), 4) for k, v in 数据包().摘要().items()}
    assert np.isfinite(list(值.values())).all()
    (C / "reference.json").write_text(json.dumps(值, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(值, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
