"""读取数据、构造 7 项特征、计算精度指标
时间约定：第 T 个刻钟的起点为起报时刻；第 h 步的目标时段为起报后的第 h 个 15 min，即第 T+h-1 个刻钟。
防泄漏规则：实际出力类特征只使用起报前已经结束的整小时。"""
import numpy as np
import pandas as pd

import config as C


def take(a, i):
    """取 a[i]，下标越界时返回空值"""
    out = np.full(len(i), np.nan)
    ok = (i >= 0) & (i < len(a))
    out[ok] = a[i[ok]]
    return out


class PVData:
    def __init__(self):
        hourly, quarter, dayahead = (pd.read_csv(f) for f in (C.HOURLY_FILE, C.QUARTER_FILE, C.DAYAHEAD_FILE))

        # 小时序列
        self.E = hourly["pv_actual_kw"].to_numpy(float)                                 # 小时实际出力，缺测为空
        self.ghi, self.dni = hourly["ghi"].to_numpy(float), hourly["dni"].to_numpy(float)     # 预报辐照度
        self.DA = dayahead["forecast_kw"].to_numpy(float)                               # 日前预测（夜间置零、负值截断）

        # 15 min 序列
        self.time = pd.DatetimeIndex(pd.to_datetime(quarter["timestamp"]))
        self.n = len(self.time)
        self.y = quarter["pv_kw"].to_numpy(float)                                       # 预测目标
        # 晴空参考功率 = 装机容量 × 晴空辐照度 / 1000；15 min 辐照量乘 4 得到平均辐照度
        self.cs = C.CAPACITY_KW * quarter["clear_sky_wh"].to_numpy(float) * 4 / 1000
        self.cs_hour = self.cs.reshape(-1, 4).mean(axis=1)

        # 短期预测按小时内晴空比例拆分到 15 min
        base = np.repeat(self.cs_hour, 4)
        ratio = np.where(base > 0, self.cs / np.where(base > 0, base, 1), 1)
        self.DA15 = np.repeat(self.DA, 4) * ratio

        day = self.time.strftime("%Y-%m-%d")
        split = np.where(day <= C.TRAIN_END, "训练集", np.where(day <= C.VALID_END, "验证集", "测试集"))
        self.split = np.where(day.isin(C.ISOLATED_DAYS), "边界日", split)

    def features(self, h, E=None):
        """第 h 步的特征。返回 (特征表, 目标刻钟下标)，第 T 行对应第 T 个刻钟起报
        E 可传入改动后的小时实测，用于防泄漏检查"""
        E = self.E if E is None else E
        T = np.arange(self.n)
        last = T // 4 - 1                  # 起报前最近一个已经结束的整小时
        target = T + h - 1                 # 目标刻钟
        target_hour = target // 4          # 目标刻钟所在小时
        cs_t = take(self.cs, target)       # 目标时段的晴空参考功率

        # 最近 4 个整小时的实测出力、晴空参考功率及两者之比（晴空参考过小时不计算比值）
        e = np.array([take(E, last - k) for k in range(4)])
        c = np.array([take(self.cs_hour, last - k) for k in range(4)])
        k = np.where(c > 50, e / np.where(c > 50, c, 1), np.nan)
        count = np.isfinite(k).sum(axis=0)
        k_mean4 = np.where(count > 0, np.nansum(k, axis=0) / np.maximum(count, 1), np.nan)

        # 辐照度修正功率：最近 3 h 实测出力之和 / 预报 GHI 之和，乘以目标时段预报 GHI
        ghi_last = np.array([take(self.ghi, last - i) for i in range(3)])
        ghi_last = np.where(np.isfinite(e[:3]), ghi_last, np.nan)      # 实测缺测的小时，预报辐照度也不计
        ghi_sum = np.nansum(ghi_last, axis=0)
        ratio = np.where(ghi_sum > 100, np.nansum(e[:3], axis=0) / np.maximum(ghi_sum, 1), np.nan)
        ghi_t = take(self.ghi, target_hour)

        f = pd.DataFrame({
            "persist": k[0] * cs_t,                                    # 前 1 h 晴空外推功率
            "persist4": k_mean4 * cs_t,                                # 前 4 h 晴空外推功率
            "E_lag24": take(E, target_hour - 24),                      # 前一日相同小时的实测出力
            "ghi_t": ghi_t,                                            # 目标时段预报 GHI
            "dni_t": take(self.dni, target_hour),                      # 目标时段预报 DNI
            "nwp_corr": np.minimum(ratio * ghi_t, C.CAPACITY_KW),      # 辐照度修正功率，不超过装机容量
            "cs_t": cs_t,                                              # 目标时段晴空参考功率
        })
        return f[list(C.FEATURES)], target

    def samples(self, h):
        """第 h 步的训练和验证样本：只取白昼且标签有效的时段"""
        f, tg = self.features(h)
        y = take(self.y, tg)
        s = np.where(tg < self.n, self.split[np.minimum(tg, self.n - 1)], "")
        ok = (take(self.cs, tg) > 0) & np.isfinite(y)
        return f, y, ok & (s == "训练集"), ok & (s == "验证集")

    def check_leakage(self, trials=60):
        """防泄漏检查：把起报时刻之后（含当前未结束小时）的实测全部改掉，特征必须不变"""
        rng = np.random.default_rng(0)
        for T in rng.integers(400, self.n - 40, trials):
            E2 = self.E.copy()
            E2[T // 4:] = rng.uniform(0, 1e4, len(E2) - T // 4)
            for h in (1, 2, 4, 9, 16):
                a, b = self.features(h)[0].iloc[T], self.features(h, E2)[0].iloc[T]
                assert np.allclose(a, b, equal_nan=True), f"起报时刻 {self.time[T]} 第 {h} 步存在泄漏"
        return True


def metrics(obs, pred):
    """RMSE、MAE、R²，只统计有效时段"""
    ok = np.isfinite(obs) & np.isfinite(pred)
    o, e = obs[ok], pred[ok] - obs[ok]
    return {"样本数": int(ok.sum()), "RMSE/kW": np.sqrt((e ** 2).mean()), "MAE/kW": np.abs(e).mean(),
            "R2": 1 - (e ** 2).sum() / ((o - o.mean()) ** 2).sum()}
