"""光伏预测。

day_ahead("2026-09-24")          短期预测：次日24个小时，CNN-LSTM，kW
intraday("2026-09-24 14:00")     超短期预测：未来4 h共16步，每步15 min，LightGBM与短期预测按步加权，kW
intraday_day("2026-09-24")       当天96次起报，返回96×16的表，供日内滚动优化使用

时间都是时段起点。只用起报时刻之前已结束的整小时实际出力，不会用到未来数据。
可预测范围：2026-07-15至2026-11-01（验证集和测试集）；划分边界日2026-09-07除外。
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ....core.project.settings import 光伏容量 as CAPACITY_KW
from ..trees import LightGBM模型
from .network import 前向

__version__ = "1.0.0"
__all__ = ["day_ahead", "intraday", "intraday_day", "info"]
_A = Path(__file__).resolve().parent / "assets"
STEPS = 16
FIRST, LAST, BOUNDARY = "2026-07-15", "2026-11-01", "2026-09-07"
FEATURES = ["temperature_2m", "cloud_amount", "dhi", "dni", "ghi", "precipitation_mm", "relative_humidity", "wind_speed",
            "pv_history_lag48h", "mean_positive_cos_zenith", "daylight_fraction", "clear_sky_ghi_hourly",
            "forecast_clear_sky_index", "diffuse_fraction"]


def info():
    return dict(name="pv", version=__version__, short="CNN-LSTM", ultra="LightGBM 16步直接预测，与短期预测按步加权",
                capacity_kw=CAPACITY_KW, first_day=FIRST, last_day=LAST, excluded_days=[BOUNDARY])


def _day(date):
    d = pd.Timestamp(date).strftime("%Y-%m-%d")
    if not FIRST <= d <= LAST or d == BOUNDARY:
        raise ValueError(f"{d}不能预测：可用范围为{FIRST}至{LAST}，{BOUNDARY}为划分边界日")
    return d


def _take(a, i):
    out = np.full(len(i), np.nan)
    ok = (i >= 0) & (i < len(a))
    out[ok] = a[i[ok]]
    return out


@lru_cache(maxsize=1)
def _hourly():
    return pd.read_csv(_A / "hourly.csv.gz", parse_dates=["timestamp"])


@lru_cache(maxsize=1)
def _net():
    with np.load(_A / "cnn_lstm.npz") as f:
        w = {k: f[k].astype(float) if f[k].dtype.kind == "f" else f[k] for k in f.files}
    if list(w.pop("feature_names")) != FEATURES:
        raise RuntimeError("特征顺序与模型文件不一致")
    return w, w.pop("mean"), w.pop("scale")


@lru_cache(maxsize=1)
def _short_all():
    """全年逐小时短期预测（后处理）：夜间置零，负值截断为0；输入有空值的日子留空。"""
    net, mean, scale = _net()
    t = _hourly()
    X = t[FEATURES].to_numpy(float).reshape(-1, 24, len(FEATURES))
    night = t["daylight_fraction"].eq(0).to_numpy().reshape(-1, 24)
    ok = np.isfinite(X).all(axis=(1, 2))
    raw = np.full(night.shape, np.nan)
    raw[ok] = 前向(net, (X[ok] - mean) / scale) * CAPACITY_KW
    post = np.where(night, 0.0, np.clip(raw, 0, None))
    post[np.isnan(raw)] = np.nan
    return pd.Series(np.round(post, 2).ravel(), index=pd.DatetimeIndex(t["timestamp"]))      # 保存的结果文件保留2位小数


def day_ahead(date):
    d = _day(date)
    s = _short_all().loc[d]
    if len(s) != 24 or s.isna().any():
        raise ValueError(f"{d}的输入特征有空值，不能做短期预测")
    return s.rename("pv_kw")


class _Ultra:
    """超短期预测：特征构造与 training/pv/intraday 一致。"""

    def __init__(self):
        h = _hourly()
        q = pd.read_csv(_A / "quarter.csv.gz", parse_dates=["timestamp"])
        self.E, self.ghi, self.dni = (h[c].to_numpy(float) for c in ("pv_actual_kw", "ghi", "dni"))
        self.time, self.n = pd.DatetimeIndex(q["timestamp"]), len(q)
        self.cs = CAPACITY_KW * q["clear_sky_wh"].to_numpy(float) * 4 / 1000
        self.cs_hour = self.cs.reshape(-1, 4).mean(axis=1)
        base = np.repeat(self.cs_hour, 4)
        self.DA15 = np.repeat(_short_all().to_numpy(), 4) * np.where(base > 0, self.cs / np.where(base > 0, base, 1), 1)
        self.w = json.loads((_A / "weights.json").read_text(encoding="utf-8"))["w"]
        self.m = [LightGBM模型(_A / f"h{k:02d}.txt") for k in range(1, STEPS + 1)]

    def features(self, T, h):
        last, target = T // 4 - 1, T + h - 1          # 起报前最近一个已结束的整小时；目标刻钟
        th, cs_t = target // 4, _take(self.cs, target)
        e = np.array([_take(self.E, last - k) for k in range(4)])
        c = np.array([_take(self.cs_hour, last - k) for k in range(4)])
        k = np.where(c > 50, e / np.where(c > 50, c, 1), np.nan)
        cnt = np.isfinite(k).sum(axis=0)
        k4 = np.where(cnt > 0, np.nansum(k, axis=0) / np.maximum(cnt, 1), np.nan)
        g = np.array([_take(self.ghi, last - i) for i in range(3)])
        g = np.where(np.isfinite(e[:3]), g, np.nan)
        gs = np.nansum(g, axis=0)
        ratio = np.where(gs > 100, np.nansum(e[:3], axis=0) / np.maximum(gs, 1), np.nan)
        ghi_t = _take(self.ghi, th)
        return np.column_stack([k[0] * cs_t, k4 * cs_t, _take(self.E, th - 24), ghi_t, _take(self.dni, th),
                                np.minimum(ratio * ghi_t, CAPACITY_KW), cs_t]), target

    def predict(self, T):
        """T：起报刻钟的位置（数组）。返回 [起报次数, 16]；超出数据范围的步留空。"""
        out = np.full((len(T), STEPS), np.nan)
        for h in range(1, STEPS + 1):
            f, tg = self.features(T, h)
            cs = _take(self.cs, tg)
            p = np.where(cs > 0, np.clip(self.m[h - 1].predict(f), 0, CAPACITY_KW), 0.0)
            v = self.w[h - 1] * p + (1 - self.w[h - 1]) * _take(self.DA15, tg)
            v = np.where(np.isfinite(v), np.where(cs > 0, np.clip(v, 0, CAPACITY_KW), 0.0), np.nan)
            out[:, h - 1] = np.where(tg < self.n, v, np.nan)
        return out


@lru_cache(maxsize=1)
def _ultra():
    return _Ultra()


def intraday(issue_time):
    t = pd.Timestamp(issue_time)
    _day(t)
    if t != t.floor("15min"):
        raise ValueError("起报时刻必须是整刻钟，如14:00、14:15")
    u = _ultra()
    v = u.predict(np.array([u.time.get_loc(t)]))[0]
    return pd.Series(v, index=pd.date_range(t, periods=STEPS, freq="15min"), name="pv_kw").dropna()


def intraday_day(date):
    d, u = _day(date), _ultra()
    T0 = u.time.get_loc(pd.Timestamp(d))
    return pd.DataFrame(u.predict(np.arange(T0, T0 + 96)), index=u.time[T0:T0 + 96], columns=range(1, STEPS + 1))
