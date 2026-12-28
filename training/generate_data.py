"""生成示例园区一年的合成气象、光伏和负荷数据。

运行：python training/generate_data.py
输出：training/data/ 下的三个 CSV。同一份 generator.toml 每次生成的结果相同。

方法
  气象  晴、多云、阴雨按马尔可夫链逐日转移，日内用自回归过程产生晴空指数，再乘以 pvlib 计算的晴空辐照度；
        “预报”由“实际”加上天气类型报错、整日偏差和小时误差得到，因此日前预测有真实的难度。
  光伏  实际辐照度经 Erbs 分解、倾斜面换算、组件温度修正和逆变器限幅得到出力（PVWatts 方法）。
  负荷  由基础负荷、三条生产线的班次、开停机爬升、空调和随机波动相加得到，日历只用公开的法定节假日。

本程序只读 generator.toml 和园区配置，不读取任何实测数据。时间戳均为时段起点。
"""
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
import pvlib

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
from industrial_ems.core.project.settings import 光伏容量, 配置, 是工作日, 是节假日      # noqa: E402

G = tomllib.loads((ROOT / "generator.toml").read_text(encoding="utf-8"))
OUT = ROOT / "data"
天数 = G["通用"]["天数"]
刻 = pd.date_range(G["通用"]["开始"], periods=天数 * 96, freq="15min")
时 = 刻[::4]
月 = 刻.month.to_numpy() - 1
TZ = 配置["位置"]["时区"]


def 自回归(rng, n, 相关):
    """均值 0、标准差 1 的一阶自回归序列。"""
    e, x = rng.normal(size=n), np.empty(n)
    x[0] = e[0]
    for i in range(1, n):
        x[i] = 相关 * x[i - 1] + np.sqrt(1 - 相关 ** 2) * e[i]
    return x


def 太阳():
    """每个刻钟中点的太阳位置和晴空辐照度，另给出小时平均的几何特征（5 min 步长计算）。"""
    地 = pvlib.location.Location(配置["位置"]["纬度"], 配置["位置"]["经度"], TZ)
    中 = (刻 + pd.Timedelta(minutes=7.5)).tz_localize(TZ)
    位 = 地.get_solarposition(中)
    晴 = 地.get_clearsky(中, model="ineichen", solar_position=位)
    细 = (pd.date_range(刻[0], periods=天数 * 288, freq="5min") + pd.Timedelta(minutes=2.5)).tz_localize(TZ)
    高 = 地.get_solarposition(细)["elevation"].to_numpy()
    余弦 = np.clip(np.sin(np.radians(高)), 0, None).reshape(-1, 12).mean(1)
    return 位, 晴["ghi"].to_numpy(), 余弦, (高 > 0).reshape(-1, 12).mean(1)


def 天气类型(rng):
    W, 类, 今 = G["天气"], [], 0
    for d in 刻[::96]:
        p = np.array(W["转移概率"][今]) * [1, 1, W["阴雨倾向"][d.month - 1]]
        今 = int(rng.choice(3, p=p / p.sum()))
        今 = W["指定天气"].get(d.strftime("%Y-%m-%d"), 今)
        类.append(今)
    return np.array(类)


def 晴空指数(rng, 类):
    W = G["天气"]
    取 = lambda k: np.array(W[k])[类]
    日均 = 取("日均晴空指数") + 取("日均晴空指数标准差") * rng.normal(size=天数)
    小时 = np.repeat(日均, 24) + np.repeat(取("小时波动"), 24) * 自回归(rng, 天数 * 24, 0.65)
    # 小时值放在小时中点，线性插到刻钟，再加云影波动
    平 = np.interp(np.arange(天数 * 96) + 0.5, np.arange(天数 * 24) * 4 + 2, 小时)
    return np.clip(平 + np.repeat(取("刻钟波动"), 96) * 自回归(rng, 天数 * 96, 0.5), 0.04, 1.08)


def 气温(rng, 类):
    W, 日序 = G["天气"], 刻.dayofyear.to_numpy(float)
    年 = W["年均气温"] + W["气温年较差"] * np.cos(2 * np.pi * (日序 - 205) / 365)
    日 = np.repeat(np.array(W["气温日较差"])[类] / 2, 96) * np.cos(2 * np.pi * (刻.hour.to_numpy() + 刻.minute.to_numpy() / 60 - 14.5) / 24)
    return 年 + 日 + np.repeat(2.2 * 自回归(rng, 天数, 0.7), 96) + 0.3 * 自回归(rng, 天数 * 96, 0.95)


def 分解(ghi, 天顶角, 时间):
    d = pvlib.irradiance.erbs(ghi, 天顶角, 时间)
    return np.nan_to_num(np.asarray(d["dni"])), np.nan_to_num(np.asarray(d["dhi"]))


def 光伏出力(rng, 位, ghi, 温, 风):
    P = G["光伏"]
    dni, dhi = 分解(ghi, 位["zenith"].to_numpy(), 位.index)
    斜 = pvlib.irradiance.get_total_irradiance(P["倾角"], P["方位角"], 位["apparent_zenith"].to_numpy(), 位["azimuth"].to_numpy(), dni, ghi, dhi)
    poa = np.nan_to_num(np.asarray(斜["poa_global"]))
    组件温 = pvlib.temperature.faiman(poa, 温, 风)
    直 = pvlib.pvsystem.pvwatts_dc(poa, 组件温, 光伏容量 * P["直流交流比"], P["温度系数"]) * (1 - P["系统损耗"])
    出 = np.clip(直 * 0.98, 0, 光伏容量) * (1 + P["测量噪声"] * rng.normal(size=len(poa)))
    出 = np.where(poa > 0, np.clip(出, 0, 光伏容量), 0.0)
    for 始, n, 余 in P["部分停机"]:
        i = 刻.get_loc(pd.Timestamp(始))
        出[i:i + 4 * n] *= 余
    for 始, n in P["缺测段"]:
        i = 刻.get_loc(pd.Timestamp(始))
        出[i:i + 4 * n] = np.nan
    return 出


def 预报(rng, 类, 指数, 温, 位, 晴ghi, 余弦, 白昼):
    """日前天气预报：小时值，比实际平滑，并带误差。"""
    F, W = G["天气预报误差"], G["天气"]
    报类 = np.where(rng.random(天数) < F["天气类型报错概率"], (类 + rng.integers(1, 3, 天数)) % 3, 类)
    时指 = 指数.reshape(-1, 4).mean(1)
    日均 = 时指.reshape(-1, 24)[:, 7:17].mean(1)
    偏 = np.where(报类 != 类, np.array(W["日均晴空指数"])[报类] - np.array(W["日均晴空指数"])[类], 0) + F["日误差标准差"] * rng.normal(size=天数)
    报指 = np.clip(np.repeat(日均 + 偏, 24) + 0.75 * (时指 - np.repeat(日均, 24)) + F["小时误差标准差"] * 自回归(rng, 天数 * 24, 0.6), 0.04, 1.08)
    晴时 = 晴ghi.reshape(-1, 4).mean(1)
    ghi = np.round(报指 * 晴时)
    中 = 位.iloc[2::4]
    dni, dhi = 分解(ghi, np.minimum(中["zenith"].to_numpy(), 89.0), 中.index)
    dhi = np.minimum(np.round(dhi), ghi)
    云 = np.clip(np.round(100 * (1.05 - 报指) / 0.85 + 6 * rng.normal(size=len(报指))), 0, 100)
    雨 = np.where(np.repeat(报类, 24) == 2, np.clip(rng.gamma(0.5, 1.6, len(报指)) - 0.4, 0, None), 0)
    湿 = np.clip(np.round(62 + 0.22 * (云 - 50) - 1.4 * (温.reshape(-1, 4).mean(1) - np.repeat(温.reshape(-1, 96).mean(1), 24)) + 4 * rng.normal(size=len(报指))), 20, 100)
    return pd.DataFrame({
        "timestamp": 时, "temperature_2m": np.round(温.reshape(-1, 4).mean(1) + F["气温误差标准差"] * 自回归(rng, len(报指), 0.8), 1),
        "cloud_amount": 云, "dhi": dhi, "dni": np.round(np.where(ghi > 0, dni, 0)), "ghi": ghi, "precipitation_mm": np.round(雨, 1), "relative_humidity": 湿,
        "wind_speed": np.round(np.clip(2.6 + 0.9 * 自回归(rng, len(报指), 0.85), 0.2, None), 1),
        "mean_positive_cos_zenith": np.round(余弦, 5), "daylight_fraction": np.round(白昼, 4), "clear_sky_ghi_hourly": np.round(晴时, 2),
        "forecast_clear_sky_index": np.round(np.where(晴时 > 50, np.clip(ghi / np.maximum(晴时, 1), 0, 2), 0), 4),
        "diffuse_fraction": np.round(np.where(ghi >= 50, dhi / np.maximum(ghi, 1), 0), 4)})


def 负荷(rng, 温):
    """返回 15 min 负荷、停产标识（按计划停产为 True）和各分项。分项只是把总负荷拆开，相加等于总负荷。"""
    L, n = G["负荷"], len(刻)
    日 = 刻.strftime("%Y-%m-%d").to_numpy()[::96]
    工 = np.array([是工作日(d) for d in 日])
    六 = np.array([pd.Timestamp(d).weekday() == 5 and not 是节假日(d) and not 是工作日(d) for d in 日])
    钟 = 刻.hour.to_numpy() + 刻.minute.to_numpy() / 60
    工刻, 六刻, 前工 = np.repeat(工, 96), np.repeat(六, 96), np.repeat(np.r_[True, 工[:-1]], 96)
    # 工作日连续生产；从停产恢复的当天 6:00 开机；周六只上白班
    计划 = np.where(工刻, 前工 | (钟 >= L["开机时刻"]), 六刻 & (钟 >= 8) & (钟 < 16))
    系 = np.where(六刻, L["周六系数"], 1.0) * np.where((钟 >= 12) & (钟 < 13), L["午休系数"], 1.0) * np.array(L["月生产系数"])[月]
    系 *= np.exp(np.repeat(L["日波动"] * 自回归(rng, 天数, 0.5), 96))
    步 = int(L["爬升小时"] * 4)                               # 开机后逐步升到正常水平
    已开 = np.zeros(n)
    for i in range(1, n):
        已开[i] = 0 if not 计划[i] else min(已开[i - 1] + 1, 步)
    已开[0] = 0
    升 = np.where(计划, 0.35 + 0.65 * 已开 / 步, 0.0)
    夜 = (钟 < 8) | (钟 >= 20)
    产 = np.stack([功 * np.where(夜, k, 1.0) * (1 + L["刻钟波动"] * 1.5 * 自回归(rng, n, 0.8)) for 功, k in zip(L["生产线_kW"], L["夜班系数"])])
    可 = np.flatnonzero(计划 & (已开 == 步))
    for i in rng.choice(可, L["短时停机次数"], replace=False):          # 非计划短停，预测模型事先不知道
        产[rng.integers(3), i:i + int(rng.integers(4, 13))] *= 0.1
    空调 = L["空调系数_kW每度"] * np.clip(温 - 24, 0, None) * np.where(计划, 1.0, 0.25)
    基 = L["基础负荷_kW"] * (1 + 0.04 * 自回归(rng, n, 0.9))
    总, 气, 泵 = 基 + 产.sum(0) * 系 * 升 + 空调, L["空压占生产比例"], L["水泵占基础比例"]
    分 = {名: 产[i] * 系 * 升 * (1 - 气) for i, 名 in enumerate(("生产一线", "生产二线", "生产三线"))}
    分 |= {"制冷站": 空调, "空压站": 产.sum(0) * 系 * 升 * 气, "水泵": 基 * 泵}
    return 总, ~计划, 分


def main():
    # 每一部分用独立的随机数流，改动一处不影响其他部分
    流 = [np.random.default_rng(s) for s in np.random.SeedSequence(G["通用"]["随机种子"]).spawn(7)]
    位, 晴ghi, 余弦, 白昼 = 太阳()
    类 = 天气类型(流[0])
    指 = 晴空指数(流[1], 类)
    温 = 气温(流[2], 类)
    风 = np.clip(2.6 + 0.9 * 自回归(流[3], len(刻), 0.97), 0.2, None)
    pv = np.round(光伏出力(流[3], 位, 指 * 晴ghi, 温, 风), 2)
    报 = 预报(流[4], 类, 指, 温, 位, 晴ghi, 余弦, 白昼)
    小时pv = pv.reshape(-1, 4).mean(1).round(2)                    # 任一刻钟缺测，整小时记为缺测
    报.insert(9, "pv_history_lag48h", np.r_[np.full(48, np.nan), 小时pv[:-48]])   # 开头两天没有历史，留空，不参与训练
    报["pv_actual_kw"] = 小时pv
    负, 停, 分 = 负荷(流[5], 温)
    停时 = 停.reshape(-1, 4)
    assert (停时.all(1) | ~停时.any(1)).all(), "停产应以整小时为单位"

    OUT.mkdir(exist_ok=True)
    存 = lambda d, f: d.to_csv(OUT / f, index=False, date_format="%Y-%m-%d %H:%M:%S", lineterminator="\n")
    存(报, "weather_pv_hourly.csv")
    存(pd.DataFrame({"timestamp": 刻, "clear_sky_wh": np.round(晴ghi / 4, 4), "pv_kw": pv}), "pv_quarter.csv")
    存(pd.DataFrame({"timestamp": 刻, "load_kw": np.round(负, 2), "stopped": 停.astype(int)}), "load_quarter.csv")
    分 = pd.DataFrame({k: np.round(v, 2) for k, v in 分.items()})
    分["照明及其他"] = (np.round(负, 2) - 分.sum(axis=1)).round(2)        # 由总负荷倒减，保证相加等于总负荷
    分.insert(0, "timestamp", 刻)
    存(分, "load_parts_quarter.csv")
    print(f"天气 晴{(类 == 0).sum()} 多云{(类 == 1).sum()} 阴雨{(类 == 2).sum()} 天；光伏年发电 {np.nansum(pv) / 4e6:.2f} GWh，"
          f"利用小时 {np.nansum(pv) / 4 / 光伏容量:.0f} h；年用电 {负.sum() / 4e6:.2f} GWh，停产 {停.sum() / 4:.0f} h")


if __name__ == "__main__":
    main()
