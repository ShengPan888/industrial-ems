# 数据生成与模型训练

平台运行不需要这个目录。先安装 `pip install -e ".[train]"`，再运行 `python training/run_all.py`。

| 文件 | 作用 |
|---|---|
| `generator.toml`、`generate_data.py` | 合成数据的参数和程序 |
| `data/` | 生成的四个 CSV |
| `pv/day_ahead/` | 光伏日前 CNN-LSTM：`tune.py` 搜索超参数，`train.py` 训练，`predict.py` 预测 |
| `pv/intraday/` | 光伏日内 LightGBM：`train.py`、`weights.py`、`predict.py` 依次运行 |
| `load/` | 负荷 XGBoost：`day_ahead.py`、`intraday.py`，加 `--tune` 搜索超参数 |
| `build_assets.py` | 把模型和数据整理成平台文件 |
| `evaluate.py`、`metrics.json` | 测试集精度 |

方法和精度见 [docs/models.md](../docs/models.md)，数据说明见 [docs/data.md](../docs/data.md)，复现说明见 [docs/reproduction.md](../docs/reproduction.md)。
