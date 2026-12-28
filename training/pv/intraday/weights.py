"""确定按步加权的权重 w_h：最终预测 = w_h × LightGBM 输出 + (1 − w_h) × 日前预测
运行：python weights.py    只用验证集确定，写入 model/weights.json"""
import json

import numpy as np

import config as C
from data import PVData
from predict import predict_lgb


def fit_weights(d, P):
    """只用验证集，逐步最小化加权后的平方误差。
    令 a = LightGBM − 短期，b = 实测 − 短期，则 w = Σab / Σa²，并限制在 0～1"""
    v = (d.split == "验证集") & np.isfinite(d.y)
    a, b = P[:, v] - d.DA15[v], d.y[v] - d.DA15[v]
    return np.clip((a * b).sum(axis=1) / (a ** 2).sum(axis=1), 0, 1)


def main():
    d = PVData()
    w = np.round(fit_weights(d, predict_lgb(d, C.MODEL_DIR)), 3)
    (C.MODEL_DIR / "weights.json").write_text(json.dumps({"w": w.tolist()}) + "\n", encoding="utf-8", newline="\n")
    print("第 1～16 步权重：", w.tolist())


if __name__ == "__main__":
    main()
