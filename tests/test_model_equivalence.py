"""平台自己计算模型，结果应和 PyTorch、LightGBM、XGBoost 原库一致。没有安装这些库时跳过。"""
import sys
from pathlib import Path

import numpy as np
import pytest

from industrial_ems.integration.models.load import predictor as 荷
from industrial_ems.integration.models.pv import predictor as 光
from industrial_ems.integration.models.trees import LightGBM模型, XGBoost模型

根 = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="三个库在 Windows 的同一进程里会冲突，正是平台不用它们的原因")


@pytest.fixture(scope="module")
def 起报():
    return np.arange(96 * 300, 96 * 340, 7)


def test_lightgbm(起报):
    lgb = pytest.importorskip("lightgbm")
    u = 光._ultra()
    for h in range(1, 17):
        f, _ = u.features(起报, h)
        f = np.vstack([f, np.full((1, f.shape[1]), np.nan)])                      # 缺失值的走向也要一致
        件 = 光._A / f"h{h:02d}.txt"
        assert np.allclose(LightGBM模型(件).predict(f), lgb.Booster(model_str=件.read_text(encoding="utf-8")).predict(f), rtol=0, atol=1e-8)


def test_xgboost(起报):
    xgb = pytest.importorskip("xgboost")
    u = 荷._ultra()
    u._fill(起报.min() - 1, 起报.max() + 16)
    for h in range(1, 17):
        f, _ = u.features(起报 + h - 1, h)
        f = np.vstack([f, np.full((1, f.shape[1]), np.nan)])
        件 = 荷._A / f"ultra_{h:02d}.json"
        b = xgb.Booster()
        b.load_model(str(件))
        assert np.allclose(XGBoost模型(件).predict(f), b.predict(xgb.DMatrix(f)), rtol=0, atol=1e-3)


def test_cnn_lstm():
    torch = pytest.importorskip("torch")
    sys.path.insert(0, str(根 / "training" / "pv" / "day_ahead"))
    try:
        from model import CNNLSTM
    finally:
        sys.path.pop(0)
    w, _, _ = 光._net()
    网 = CNNLSTM(w["conv.0.weight"].shape[0], w["conv.0.weight"].shape[2], w["head.weight"].shape[1] * 2)
    网.load_state_dict({k: torch.tensor(v) for k, v in w.items()}, strict=False)
    x = np.random.default_rng(0).normal(size=(50, 24, 14))
    with torch.no_grad():
        甲 = 网.double().eval()(torch.tensor(x)).numpy()
    assert np.allclose(甲, 光.前向(w, x), rtol=0, atol=1e-6)
