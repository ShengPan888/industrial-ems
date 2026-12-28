"""负荷预测。

day_ahead("2026-09-24")          短期预测：次日24个小时，XGBoost，kW
intraday("2026-09-24 14:00")     超短期预测：未来4 h共16步，每步15 min，XGBoost，kW
intraday_day("2026-09-24")       当天96次起报，返回96×16的表，供日内滚动优化使用

时间都是时段起点。只用发布（起报）时刻之前已结束时段的负荷；停产安排假定事先已知。
可预测范围：2026-07-16至2026-11-01（验证集和测试集）。
负荷是合成数据。
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ....core.project.settings import 节假日 as HOLIDAYS
from ..trees import XGBoost模型

__version__ = "1.0.0"
__all__ = ["day_ahead", "intraday", "intraday_day", "info"]
_A = Path(__file__).resolve().parent / "assets"
STEPS, CAP = 16, 24
FIRST, LAST = "2026-07-16", "2026-11-01"
FEATURES = ["发布前1h负荷_kW", "前一可得日同期负荷_kW", "滞后168h负荷_kW", "近期生产负荷水平_kW", "次日停产总时长_h",
            "距上次工况切换时长_h", "距下次工况切换时长_h", "发布时工况持续时长_h", "小时", "节假日标识"]


def info():
    return dict(name="load", version=__version__, short="XGBoost，预测与近期生产负荷水平的偏差",
                ultra="XGBoost 16步直接预测，预测负荷变化量", first_day=FIRST, last_day=LAST, data="合成负荷")


def _day(date):
    d = pd.Timestamp(date).strftime("%Y-%m-%d")
    if not FIRST <= d <= LAST:
        raise ValueError(f"{d}不能预测：可用范围为{FIRST}至{LAST}")
    return d


def _model(name):
    return XGBoost模型(_A / name)


def _read(name):
    d = pd.read_csv(_A / name, parse_dates=["timestamp"])
    return pd.DatetimeIndex(d["timestamp"]), d["load_kw"].to_numpy(float), d["stopped"].to_numpy(int)


class _Short:
    """短期预测：特征构造与 training/load 一致，按天计算。"""

    def __init__(self):
        self.t, self.y, self.s = _read("hourly.csv.gz")
        n, s = len(self.y), self.s
        self.run = np.ones(n, int)                                      # 每个小时所处工况已持续的小时数
        for i in range(1, n):
            self.run[i] = self.run[i - 1] + 1 if s[i] == s[i - 1] else 1
        self.m = _model("short.json")
        self.stop_mean = json.loads((_A / "meta.json").read_text(encoding="utf-8"))["stop_mean_kw"]

    @lru_cache(maxsize=400)
    def predict(self, day):
        y, s, t = self.y, self.s, self.t
        d0 = t.get_loc(pd.Timestamp(day))
        issue = d0 - 6                                                  # 前一日18:00发布
        level = y[np.flatnonzero(s[:issue] == 0)[-24:]].mean()
        stop, lasted = s[d0:d0 + 24].sum(), min(self.run[issue - 1], 168)
        hol = int(any(a <= day <= b for a, b in HOLIDAYS))
        rows = []
        for h in range(24):
            i = d0 + h
            later = np.flatnonzero(s[i + 1:d0 + 24] != s[i])
            rows.append([y[issue - 1], y[i - 24] if h < 18 else y[i - 48], y[i - 168], level, stop, min(self.run[i], 24),
                         later[0] + 1 if len(later) else 24, lasted, h, hol])
        p = self.m.predict(np.array(rows, float)) + level
        return np.where(s[d0:d0 + 24] == 1, self.stop_mean, p)


@lru_cache(maxsize=1)
def _short():
    return _Short()


def day_ahead(date):
    d = _day(date)
    return pd.Series(_short().predict(d), index=pd.date_range(d, periods=24, freq="h"), name="load_kw")


class _Ultra:
    """超短期预测：特征构造与 training/load 一致。"""

    def __init__(self):
        self.t, self.y, off = _read("quarter.csv.gz")
        self.off = off.astype(bool)
        prod = np.flatnonzero(~self.off)
        self.n_prod = np.searchsorted(prod, np.arange(len(self.y) + 1))
        self.cum = np.r_[0, np.cumsum(self.y[prod])]
        self.m = [_model(f"ultra_{k:02d}.json") for k in range(1, STEPS + 1)]
        self.da = np.full(len(self.y), np.nan)                          # 短期预测，按需填入，小时内4个时段取相同值

    def _fill(self, a, b):
        for d in pd.date_range(self.t[a].floor("D"), self.t[b].floor("D")):
            i = self.t.get_loc(d)
            if np.isnan(self.da[i]):
                self.da[i:i + 96] = np.repeat(_short().predict(d.strftime("%Y-%m-%d")), 4)

    def features(self, g, h):
        y, off, da, now = self.y, self.off, self.da, g - h              # g目标时段，now当前时段（已结束）
        w = y[now[:, None] - np.arange(16)]
        cur, k = w[:, 0], self.n_prod[now + 1]
        level = (self.cum[k] - self.cum[k - 96]) / 96
        since, until = np.full(len(g), CAP, float), np.full(len(g), CAP, float)
        for d in range(CAP, 0, -1):
            since = np.where(off[g - d] != off[g], d, since)
            until = np.where(off[np.minimum(g + d, len(y) - 1)] != off[g], d, until)
        return np.column_stack([cur, w[:, 1] - cur, w[:, 2] - cur, w[:, 3] - cur, w[:, 4] - cur, w.mean(1), w.std(1), level,
                                y[g - 96], y[g - 96] - y[g - h - 96], da[g], da[g] - da[now], cur - da[now],
                                since / 4, until / 4, self.t.hour[g]]).astype(float), cur

    def predict(self, T):
        """T：起报刻钟的位置（数组）。返回 [起报次数, 16]；超出数据范围的步留空。"""
        self._fill(T.min() - 1, min(T.max() + STEPS - 1, len(self.y) - 1))
        out = np.full((len(T), STEPS), np.nan)
        for h in range(1, STEPS + 1):
            g = T + h - 1
            ok = g < len(self.y)
            if ok.any():
                f, cur = self.features(g[ok], h)
                out[ok, h - 1] = np.clip(cur + self.m[h - 1].predict(f), 0, None)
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
    v = u.predict(np.array([u.t.get_loc(t)]))[0]
    return pd.Series(v, index=pd.date_range(t, periods=STEPS, freq="15min"), name="load_kw").dropna()


def intraday_day(date):
    d, u = _day(date), _ultra()
    T0 = u.t.get_loc(pd.Timestamp(d))
    return pd.DataFrame(u.predict(np.arange(T0, T0 + 96)), index=u.t[T0:T0 + 96], columns=range(1, STEPS + 1))
