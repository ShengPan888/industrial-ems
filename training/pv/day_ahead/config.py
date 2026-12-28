"""CNN-LSTM 光伏日前预测：路径与超参数"""
import json
import sys
from pathlib import Path

# ---------- 路径 ----------
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2] / "src"))
from industrial_ems.core.project.clock import 算例日 as CASE_DAY           # noqa: E402
from industrial_ems.core.project.settings import 光伏容量 as CAPACITY_KW   # noqa: E402

DATA_FILE = ROOT.parents[1] / "data" / "weather_pv_hourly.csv"
MODEL = ROOT / "model" / "best_model.pt"
BEST_PARAMS = ROOT / "model" / "best_params.json"            # tune.py 的搜索结果
OUT = ROOT / "output"

HOURS = 24                  # 每个样本为一个完整自然日

# 14 项输入特征，顺序必须与权重文件一致
FEATURES = [
    "temperature_2m",             # 气温，℃
    "cloud_amount",               # 云量，%
    "dhi",                        # 水平面散射辐照度，W/m²
    "dni",                        # 法向直接辐照度，W/m²
    "ghi",                        # 水平面总辐照度，W/m²
    "precipitation_mm",           # 降水量，mm
    "relative_humidity",          # 相对湿度，%
    "wind_speed",                 # 风速，m/s
    "pv_history_lag48h",          # 滞后 48 h 历史出力，kW
    "mean_positive_cos_zenith",   # 平均太阳天顶角余弦（夜间取 0）
    "daylight_fraction",          # 白昼比例
    "clear_sky_ghi_hourly",       # 晴空辐照度，W/m²
    "forecast_clear_sky_index",   # 预报晴空指数
    "diffuse_fraction",           # 散射占比
]

# ---------- 数据集划分（按完整自然日） ----------
TRAIN_END = "2026-07-14"                       # 训练集名义截止日
VALID_END = "2026-09-07"                       # 验证集名义截止日，其后为测试集
ISOLATED_DAYS = ["2026-07-14", "2026-09-07"]   # 划分边界日，剔除

# ---------- 超参数：由 tune.py 在验证集上选出 ----------
_P = json.loads(BEST_PARAMS.read_text(encoding="utf-8"))["params"] if BEST_PARAMS.exists() else {}
CONV_WIDTH = _P.get("conv_width", 16)          # 第一层卷积通道数，第二层为其 2 倍
KERNEL_SIZE = _P.get("kernel_size", 3)
HIDDEN_SIZE = _P.get("hidden_size", 64)        # LSTM 层 1 隐藏单元数，层 2 为其一半
DROPOUT = _P.get("dropout", 0.2)
LEARNING_RATE = _P.get("learning_rate", 1e-3)
WEIGHT_DECAY = _P.get("weight_decay", 1e-5)
BATCH_SIZE = _P.get("batch_size", 32)

# ---------- 固定的训练设置 ----------
SEED = 42
RAMP_LAMBDA = 0.5                       # 爬坡损失权重
LR_PATIENCE = 15                        # 验证集损失连续 15 轮未下降，学习率减半
LR_FACTOR = 0.5
MIN_LR = 1e-6
GRAD_CLIP = 1.0
STOP_PATIENCE = 50                      # 验证集均方误差连续 50 轮未改善，停止训练
MAX_EPOCHS = 500
