"""LightGBM 光伏日内预测：路径与超参数"""
import sys
from pathlib import Path

# ---------- 路径 ----------
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2] / "src"))
from industrial_ems.core.project.clock import 算例日 as CASE_DAY           # noqa: E402
from industrial_ems.core.project.settings import 光伏容量 as CAPACITY_KW   # noqa: E402

HOURLY_FILE = ROOT.parents[1] / "data" / "weather_pv_hourly.csv"     # 天气预报和小时出力
QUARTER_FILE = ROOT.parents[1] / "data" / "pv_quarter.csv"           # 15 min 出力与晴空辐照量
DAYAHEAD_FILE = ROOT.parent / "day_ahead" / "output" / "forecast.csv"   # CNN-LSTM 日前预测
MODEL_DIR = ROOT / "model"                                          # 16 个模型、加权权重、训练信息
OUT = ROOT / "output"

# ---------- 基本参数 ----------
H = 16                       # 预测步数：未来 4 h，每步 15 min
SEED = 42                    # 随机种子

# ---------- 数据集划分（与短期预测一致） ----------
TRAIN_END = "2026-07-14"
VALID_END = "2026-09-07"
ISOLATED_DAYS = ["2026-07-14", "2026-09-07"]      # 划分边界日，剔除

# ---------- 7 项输入特征，顺序与模型文件一致 ----------
FEATURES = {
    "persist": "前1 h晴空外推功率",
    "persist4": "前4 h晴空外推功率",
    "E_lag24": "前24 h同期功率",
    "ghi_t": "水平面总辐照度",
    "dni_t": "法向直接辐照度",
    "nwp_corr": "辐照度修正功率",
    "cs_t": "晴空参考功率",
}

# ---------- 候选超参数组合：每一步各训练 5 次，取验证集误差最小的一组 ----------
# num_leaves 叶子节点数；learning_rate 学习率；min_child_samples 叶子最少样本数；
# feature_fraction 每棵树抽取的特征比例；bagging_fraction 每次抽取的样本比例；lambda_l2 L2 正则化系数
GRID = [
    dict(num_leaves=31, learning_rate=0.05, min_child_samples=20, feature_fraction=0.85, bagging_fraction=0.85, bagging_freq=1, lambda_l2=1.0),
    dict(num_leaves=15, learning_rate=0.03, min_child_samples=40, feature_fraction=0.70, bagging_fraction=0.80, bagging_freq=1, lambda_l2=5.0),
    dict(num_leaves=63, learning_rate=0.04, min_child_samples=10, feature_fraction=0.90, bagging_fraction=0.90, bagging_freq=1, lambda_l2=1.0),
    dict(num_leaves=31, learning_rate=0.02, min_child_samples=60, feature_fraction=0.60, bagging_fraction=0.70, bagging_freq=1, lambda_l2=10.0),
    dict(num_leaves=7, learning_rate=0.08, min_child_samples=15, feature_fraction=0.90, bagging_fraction=0.90, bagging_freq=1, lambda_l2=0.5),
]
MAX_TREES = 900              # 树的数量上限
STOP_ROUNDS = 60             # 早停：验证集误差连续 60 轮未下降
