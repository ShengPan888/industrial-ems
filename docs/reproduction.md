# 复现

## 复现算例和测试

```bash
pip install -e ".[dev]"
pytest
python -m tests.acceptance.check_reference_numbers     # 逐项打印算例数字
python -m tests.acceptance.check_workflow              # 逐项打印需求响应全流程
```

## 从头训练

```bash
pip install -e ".[dev,train]"
python training/run_all.py             # 用已选定的超参数，两核 CPU 约 1—3 分钟
python training/run_all.py --tune      # 连超参数搜索一起重做，两核 CPU 约 10—20 分钟
```

依次执行：生成数据 → 训练光伏日前、光伏日内、负荷日前、负荷日内模型 → 整理成平台文件 → 评价。也可以单独运行 `training/` 下的各个脚本。

`training/pv/day_ahead` 是光伏日前，`training/pv/intraday` 是光伏日内（要先有日前预测的 `output/forecast.csv`），`training/load` 是负荷。

## 能复现到什么程度

| 环境 | 结果 |
|---|---|
| 与 `training/metrics.json` 中的软件版本相同，Linux CPU | 模型和数据文件逐字节相同 |
| 软件版本、操作系统或 CPU 不同 | 模型可能有细微差别，精度应接近 |

重新训练后，算例数字可能变化，回归测试会报“不符”。确认变化合理后，更新基准：

```bash
python -m tests.acceptance.reference
```

基准只能发现“结果变了”，不能证明结果正确。正确性由 `tests/test_dispatch_model.py` 的约束检查、手算和另一求解器核对来保证。

## 换成自己的数据

1. 按 [data.md](data.md) 的列名准备 `training/data/` 下的四个 CSV，时间范围为完整的 365 天。
2. 修改 `config/example_park.toml` 的容量、储能和电价。
3. 训练集、验证集、测试集的日期写在各训练脚本开头，可预测日期写在 `integration/models/*/predictor.py`。
4. 依次运行除 `generate_data.py` 以外的步骤。

公开自己的数据之前，请先确认有权发布。
