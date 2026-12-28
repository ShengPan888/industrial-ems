"""读取数据、划分样本、计算标准化参数"""
import numpy as np
import pandas as pd

import config as C


def load_samples():
    """把逐小时表整理为按日样本，返回字典"""
    x = pd.read_csv(C.DATA_FILE)
    time = pd.DatetimeIndex(pd.to_datetime(x["timestamp"]))

    X = x[C.FEATURES].to_numpy(float).reshape(-1, C.HOURS, len(C.FEATURES))      # [365, 24, 14]
    obs = x["pv_actual_kw"].to_numpy(float).reshape(-1, C.HOURS)   # 缺测为空值
    day = time.strftime("%Y-%m-%d").to_numpy()[::C.HOURS]

    # 剔除输入含空值的日样本；划分边界日不参与训练和评价
    complete = np.isfinite(X).all(axis=(1, 2))
    isolated = np.isin(day, C.ISOLATED_DAYS)
    usable = complete & ~isolated
    split = np.where(day <= C.TRAIN_END, "训练集", np.where(day <= C.VALID_END, "验证集", "测试集"))
    return dict(time=time, day=day, X=X, obs=obs, complete=complete, usable=usable, split=split,
                night=x["daylight_fraction"].eq(0).to_numpy().reshape(-1, C.HOURS))


def fit_scaler(s):
    """标准化参数只用训练集计算，再用于验证集和测试集"""
    z = s["X"][s["usable"] & (s["split"] == "训练集")].reshape(-1, len(C.FEATURES))
    return z.mean(axis=0), z.std(axis=0)


def loss_scales(s):
    """训练集出力的标准差 σp 与小时变化量的标准差 σr（容量缩放后，只用有效标签）"""
    p = s["obs"][s["usable"] & (s["split"] == "训练集")] / C.CAPACITY_KW
    return np.nanstd(p), np.nanstd(np.diff(p, axis=1))


def metrics(obs, pred):
    """RMSE、MAE、R²，只统计有效时段"""
    ok = np.isfinite(obs) & np.isfinite(pred)
    o, e = obs[ok], pred[ok] - obs[ok]
    return {"有效小时数": int(ok.sum()), "RMSE/kW": np.sqrt((e ** 2).mean()), "MAE/kW": np.abs(e).mean(),
            "R2": 1 - (e ** 2).sum() / ((o - o.mean()) ** 2).sum()}
