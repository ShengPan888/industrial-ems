"""光伏日内预测主程序：读取模型和权重，输出 16 步滚动预测并评价精度。
运行：python predict.py"""
import json

import lightgbm as lgb
import numpy as np
import pandas as pd

import config as C
from data import PVData, metrics, take


def predict_lgb(d, folder):
    """16 个模型的输出。返回 P[h-1, 目标刻钟]；起报时刻 T 的第 h 步为 P[h-1, T+h-1]"""
    P = np.full((C.H, d.n), np.nan)
    for h in range(1, C.H + 1):
        f, tg = d.features(h)
        m = lgb.Booster(model_str=(folder / f"h{h:02d}.txt").read_text(encoding="utf-8"))
        p = np.where(take(d.cs, tg) > 0, np.clip(m.predict(f), 0, C.CAPACITY_KW), 0.0)   # 夜间置零，其余限制在 0～装机容量
        ok = tg < d.n
        P[h - 1, tg[ok]] = p[ok]
    P[:, d.split == "边界日"] = np.nan
    return P


def blend(d, P, w):
    """与短期预测按步加权，加权后再次夜间置零并限幅"""
    F = w[:, None] * P + (1 - w[:, None]) * d.DA15
    return np.where(np.isfinite(F), np.where(d.cs > 0, np.clip(F, 0, C.CAPACITY_KW), 0.0), np.nan)


def main():
    folder = C.MODEL_DIR
    C.OUT.mkdir(exist_ok=True)

    d = PVData()
    print("防泄漏检查通过：", d.check_leakage())
    w = np.array(json.loads((folder / "weights.json").read_text(encoding="utf-8"))["w"])
    F = blend(d, predict_lgb(d, folder), w)

    # ---------- 1. 各数据集、各提前时间的精度 ----------
    rows = []
    for s in ("训练集", "验证集", "测试集"):
        g = (d.split == s) & np.isfinite(d.DA15)               # 与短期预测采用相同的评价时段
        rows.append({"数据集": s, "预测结果": "日前预测", **metrics(d.y[g], d.DA15[g])})
        rows += [{"数据集": s, "预测结果": f"提前{h * 15} min", **metrics(d.y[g], F[h - 1, g])} for h in range(1, C.H + 1)]
        rows.append({"数据集": s, "预测结果": "16个时段合计", **metrics(np.tile(d.y[g], C.H), F[:, g].ravel())})
    t = pd.DataFrame(rows).round({"RMSE/kW": 2, "MAE/kW": 2, "R2": 3})
    t.to_csv(C.OUT / "metrics.csv", index=False, encoding="utf-8-sig")
    print(t[(t["数据集"] == "测试集") & t["预测结果"].isin(["日前预测", "提前15 min", "提前60 min", "提前120 min", "提前240 min", "16个时段合计"])].to_string(index=False))

    # ---------- 2. 算例日（提前 1 h） ----------
    g = d.time.strftime("%Y-%m-%d") == C.CASE_DAY
    m = metrics(d.y[g], F[3, g])
    print(f"算例日提前1 h：RMSE {m['RMSE/kW']:.2f} kW，MAE {m['MAE/kW']:.2f} kW，R² {m['R2']:.3f}，发电量 {F[3, g].sum() / 4:.0f} kWh")

    json.dump(rows, open(C.OUT / "metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
