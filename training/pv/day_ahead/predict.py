"""用训练好的 CNN-LSTM 预测全年，并评价精度。
运行：python predict.py"""
import json

import numpy as np
import pandas as pd
import torch

import config as C
from data import load_samples, metrics
from model import CNNLSTM


def load_model(path=C.MODEL):
    """读取权重和标准化参数"""
    ck = torch.load(path, map_location="cpu", weights_only=True)
    assert list(ck["feature_names"]) == C.FEATURES, "特征顺序与权重文件不一致"
    p = ck["params"]
    net = CNNLSTM(p["conv_width"], p["kernel_size"], p["hidden_size"], p["dropout"])
    net.load_state_dict(ck["model_state"])
    return net.eval(), np.asarray(ck["mean"], float), np.asarray(ck["scale"], float)


def main():
    net, mean, scale = load_model()
    s = load_samples()

    # ---------- 1. 预测：输入含空值的日不预测 ----------
    raw = np.full(s["obs"].shape, np.nan)
    x = torch.tensor((s["X"][s["complete"]] - mean) / scale, dtype=torch.float32)
    with torch.no_grad():
        raw[s["complete"]] = net(x).numpy().astype(float) * C.CAPACITY_KW     # 乘装机容量，还原为 kW

    # ---------- 2. 后处理：供算例日展示和调度使用 ----------
    post = np.where(s["night"], 0.0, np.clip(raw, 0, None))                   # 夜间置零，其余负值截断为 0
    post[np.isnan(raw)] = np.nan

    # 划分边界日不参与评价
    iso = np.isin(s["day"], C.ISOLATED_DAYS)
    obs = s["obs"].copy(); obs[iso] = raw[iso] = post[iso] = np.nan

    # ---------- 3. 指标 ----------
    rows = {n: metrics(obs[s["split"] == n], post[s["split"] == n]) for n in ("训练集", "验证集", "测试集")}
    k = s["day"] == C.CASE_DAY
    rows[f"算例日 {C.CASE_DAY}"] = metrics(obs[k], post[k])
    t = pd.DataFrame(rows).T.rename_axis("数据集")
    print(t.round({"RMSE/kW": 2, "MAE/kW": 2, "R2": 3}).to_string())
    print(f"算例日预测发电量 {post[k].sum():.0f} kWh，实测 {obs[k].sum():.0f} kWh")

    # ---------- 4. 保存 ----------
    C.OUT.mkdir(exist_ok=True)
    pd.DataFrame({"timestamp": s["time"], "split": np.repeat(s["split"], C.HOURS), "actual_kw": obs.ravel(), "forecast_kw": post.ravel()}
                 ).to_csv(C.OUT / "forecast.csv", index=False, float_format="%.2f", lineterminator="\n")
    (C.OUT / "metrics.json").write_text(json.dumps({k: {a: round(float(b), 4) for a, b in v.items()} for k, v in rows.items()}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
