"""数据结构、日历和四个预测模型。"""
import gzip
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import industrial_ems
from industrial_ems.core.project import settings
from industrial_ems.inference.forecasting import 数据
from industrial_ems.integration.models import load, pv

资产 = Path(industrial_ems.__file__).parent / "integration"
训练 = Path(__file__).resolve().parents[1] / "training" / "data"


@pytest.mark.parametrize("文件, 行数, 列", [
    ("weather_pv_hourly.csv", 8760, ["timestamp", "ghi", "dni", "dhi", "pv_history_lag48h", "pv_actual_kw"]),
    ("pv_quarter.csv", 35040, ["timestamp", "clear_sky_wh", "pv_kw"]), ("load_quarter.csv", 35040, ["timestamp", "load_kw", "stopped"])])
def test_schema(文件, 行数, 列):
    d = pd.read_csv(训练 / 文件, parse_dates=["timestamp"])
    assert len(d) == 行数 and set(列) <= set(d.columns) and d["timestamp"].is_monotonic_increasing and d["timestamp"].is_unique


def test_physical_plausibility():
    w, q, l = (pd.read_csv(训练 / f) for f in ("weather_pv_hourly.csv", "pv_quarter.csv", "load_quarter.csv"))
    assert q["pv_kw"].max() <= settings.光伏容量 and q["pv_kw"].min() >= 0
    assert q.loc[q["clear_sky_wh"] == 0, "pv_kw"].fillna(0).max() < 0.02 * settings.光伏容量          # 夜间不发电
    assert (w["dhi"] <= w["ghi"]).all() and w[["ghi", "pv_actual_kw"]].corr().iloc[0, 1] > 0.85
    assert l["load_kw"].min() > 0 and l.groupby("stopped")["load_kw"].mean().diff().iloc[1] < -1000


def test_packaged_data_matches_training_data():
    for 包, 源, 列 in (("models/load/assets/quarter.csv.gz", "load_quarter.csv", "load_kw"), ("models/pv/assets/hourly.csv.gz", "weather_pv_hourly.csv", "pv_actual_kw")):
        assert np.allclose(pd.read_csv(gzip.open(资产 / 包))[列], pd.read_csv(训练 / 源)[列], equal_nan=True)


def test_calendar():
    assert settings.是工作日("2026-09-20") and not settings.是工作日("2026-09-19") and not settings.是工作日("2026-10-01")
    assert settings.基线参考日("2026-09-24") == ["2026-09-18", "2026-09-20", "2026-09-21", "2026-09-22", "2026-09-23"]
    价, 类 = settings.分时电价()
    assert len(价) == len(类) == 24


@pytest.mark.parametrize("模型", [pv, load])
def test_model_interface(模型):
    日前, 日内, 全天 = 模型.day_ahead("2026-09-24"), 模型.intraday("2026-09-24 14:00"), 模型.intraday_day("2026-09-24")
    assert len(日前) == 24 and len(日内) == 16 and 全天.shape == (96, 16) and (日前 >= 0).all()
    assert np.allclose(全天.iloc[56], 日内)
    with pytest.raises(ValueError):
        模型.day_ahead("2025-01-01")
    with pytest.raises(ValueError):
        模型.intraday("2026-09-24 14:07")


def test_forecast_does_not_see_the_future(monkeypatch):
    """把起报时刻之后的实际值全部改掉，预测不能变。"""
    from industrial_ems.integration.models.load import predictor as 荷
    from industrial_ems.integration.models.pv import predictor as 光
    前 = pv.intraday("2026-09-24 11:00"), load.intraday("2026-09-24 11:00")
    u, v = 光._ultra(), 荷._ultra()
    i, j = u.time.get_loc(pd.Timestamp("2026-09-24 11:00")), v.t.get_loc(pd.Timestamp("2026-09-24 11:00"))
    monkeypatch.setattr(u, "E", np.r_[u.E[:i // 4], np.full(len(u.E) - i // 4, 9999.0)])
    y = np.r_[v.y[:j], np.full(len(v.y) - j, 9999.0)]
    monkeypatch.setattr(v, "y", y)
    monkeypatch.setattr(v, "cum", np.r_[0, np.cumsum(y[np.flatnonzero(~v.off)])])
    assert np.allclose(前[0], pv.intraday("2026-09-24 11:00")) and np.allclose(前[1], load.intraday("2026-09-24 11:00"))


def test_dataset_version_is_verified():
    D = 数据()
    assert D.核对() == []
