"""
负荷短期（日前）预测
================================================
做什么：每天18:00发布一次，预测次日0:00—23:00共24个小时的负荷。
怎么做：1) 按次日停产计划，把每个小时分成“停产”和“生产”；
        2) 停产小时：直接取训练集停产时段的平均负荷；
        3) 生产小时：XGBoost预测“负荷 - 近期生产负荷水平”的偏差，再加回近期生产负荷水平。

运行方法（在 training/load 中打开命令行）：
    python day_ahead.py           用选定的超参数训练并预测（几秒钟）
    python day_ahead.py --tune    重新做一遍超参数搜索（耗时较长）
结果保存在 output 文件夹，不影响平台使用的模型。
"""
import sys
import json
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from industrial_ems.core.project.settings import 节假日 as HOLIDAYS      # noqa: E402

# ---------------------------------------------------------------- 1. 路径与常量
HERE = Path(__file__).resolve().parent                     # 本代码所在文件夹
DATA = HERE.parent / "data" / "load_quarter.csv"
OUT = HERE / "output"

TARGET = "负荷_kW"            # 预测对象
BASE = "近期生产负荷水平_kW"       # 偏差的基准
OFF = "停产标识"                  # 1=停产，0=生产

# 输入特征共11项。停产标识只用来区分工况，其余10项输入XGBoost。
# 注意：特征的先后顺序不要改动，否则结果会有细微差别。
FEATURES = [
    "发布前1h负荷_kW",            # 前一日17:00—18:00的平均负荷，目标日24个小时取值相同
    "前一可得日同期负荷_kW",       # 0—17时取滞后24 h，18—23时取滞后48 h
    "滞后168h负荷_kW",            # 一周前同一小时的负荷
    "近期生产负荷水平_kW",         # 发布前最近24个生产小时的平均负荷
    "次日停产总时长_h",
    "距上次工况切换时长_h",
    "距下次工况切换时长_h",
    "发布时工况持续时长_h",       # 前一日18:00发布时，当时工况已持续的小时数，上限168
    "小时",
    "节假日标识",
]

# 样本划分：均为完整自然日；2026-07-15为划分边界日，剔除
SPLIT = {
    "训练集": ("2025-11-09", "2026-07-14"),
    "验证集": ("2026-07-16", "2026-09-07"),
    "测试集": ("2026-09-08", "2026-11-01"),
}

# 超参数：由 --tune 搜索得到，存在 model/day_ahead_params.json
PARAMS_FILE = HERE / "model" / "day_ahead_params.json"
PARAMS = {
    "objective": "reg:squarederror", "tree_method": "hist", "max_depth": 4, "min_child_weight": 12, "subsample": 1.0,
    "colsample_bytree": 1.0, "reg_lambda": 5, "reg_alpha": 0, "learning_rate": 0.05, "nthread": 2,
}
N_TREES = 100
if PARAMS_FILE.exists():
    _存 = json.loads(PARAMS_FILE.read_text(encoding="utf-8"))
    PARAMS, N_TREES = _存["params"], _存["n_trees"]
SEED = 42           # 随机种子


# ---------------------------------------------------------------- 2. 读数据
def read_load(path=DATA):
    """由 15 min 负荷得到小时负荷。时间戳为时段起点，如17:00表示17:00—18:00的平均负荷。"""
    d = pd.read_csv(path, parse_dates=["timestamp"]).set_index("timestamp").resample("h").mean()
    assert len(d) == 8760, "小时数据应为8760行"
    return d["load_kw"].rename(TARGET), d["stopped"].astype(int)


# ---------------------------------------------------------------- 3. 构造特征
def build_features(load, off, keep_boundary=False):
    """
    逐日构造11项特征。历史负荷只用发布时刻（前一日18:00）之前已结束的时段。
    keep_boundary：是否保留边界日7月15日。该日不参与训练和评价，
                   但超短期预测在7月16日凌晨起报时，要用到它的日前预测值。
    """
    y, s, idx = load.to_numpy(), off.to_numpy(), load.index
    n = len(y)

    # 每个小时所处工况已持续的小时数（切换后第1个小时记1）
    run = np.ones(n, int)
    for i in range(1, n):
        run[i] = run[i - 1] + 1 if s[i] == s[i - 1] else 1

    holiday = np.zeros(n, int)
    for a, b in HOLIDAYS:
        holiday[(idx >= a) & (idx < pd.Timestamp(b) + pd.Timedelta(days=1))] = 1

    rows = []
    for d0 in range(168, n, 24):              # d0为目标日0:00的位置；前7天没有滞后168 h负荷
        issue = d0 - 6                        # 发布时刻：前一日18:00
        last_prod = np.flatnonzero(s[:issue] == 0)[-24:]      # 发布前最近24个生产小时
        level = y[last_prod].mean()
        stop_hours = s[d0:d0 + 24].sum()                      # 次日停产总时长
        lasted = min(run[issue - 1], 168)                     # 发布时工况持续时长，24个小时取值相同
        for h in range(24):
            i = d0 + h
            # 当日内距下一次工况切换的小时数；当日内无切换时记24
            later = np.flatnonzero(s[i + 1:d0 + 24] != s[i])
            to_next = later[0] + 1 if len(later) else 24
            rows.append([
                idx[i],
                y[issue - 1],                             # 发布前1 h负荷
                y[i - 24] if h < 18 else y[i - 48],       # 前一可得日同期负荷
                y[i - 168],                               # 滞后168 h负荷
                level,
                s[i],                                     # 停产标识
                stop_hours,
                min(run[i], 24),                          # 距上次工况切换时长
                to_next,                                  # 距下次工况切换时长
                lasted,
                h,
                holiday[i],
                y[i],                                     # 标签，不作输入
            ])
    cols = ["时间起点"] + FEATURES[:4] + [OFF] + FEATURES[4:] + [TARGET]
    X = pd.DataFrame(rows, columns=cols).set_index("时间起点")
    X["数据集"] = "边界日"
    for name, (a, b) in SPLIT.items():
        X.loc[a:b, "数据集"] = name
    return X if keep_boundary else X[X["数据集"] != "边界日"]


# ---------------------------------------------------------------- 4. 训练与预测
def to_dmatrix(D):
    """输入为10项特征，训练目标为负荷与近期生产负荷水平的偏差。"""
    return xgb.DMatrix(D[FEATURES].astype(float), D[TARGET] - D[BASE])


def fit(train, params=PARAMS, n_trees=N_TREES, seed=SEED):
    """只用生产小时训练XGBoost；停产小时只计算一个平均值。"""
    prod = train[train[OFF] == 0]
    model = xgb.train({**params, "seed": seed}, to_dmatrix(prod), n_trees)
    stop_mean = train.loc[train[OFF] == 1, TARGET].mean()
    return model, stop_mean


def predict(fitted, D):
    """两类时段分别预测后合并。"""
    model, stop_mean = fitted
    prod_pred = model.predict(xgb.DMatrix(D[FEATURES].astype(float))) + D[BASE].to_numpy()
    return np.where(D[OFF] == 1, stop_mean, prod_pred)


def score(true, pred):
    """评价指标：RMSE、MAE、MAPE、R²。"""
    true, pred = np.asarray(true, float), np.asarray(pred, float)
    e = pred - true
    return {
        "RMSE/kW": np.sqrt((e ** 2).mean()),
        "MAE/kW": np.abs(e).mean(),
        "MAPE/%": 100 * (np.abs(e) / true).mean(),
        "R2": 1 - (e ** 2).sum() / ((true - true.mean()) ** 2).sum(),
    }


# ---------------------------------------------------------------- 5. 超参数搜索（可选）
# 三折时间递进验证：每折用较早的数据训练，用其后的数据验证；测试集不参与
FOLDS = [
    ("2026-04-29", "2026-05-01", "2026-06-14"),   # 训练截止日，验证开始日，验证结束日
    ("2026-06-13", "2026-06-15", "2026-07-13"),
    ("2026-07-14", "2026-07-16", "2026-09-07"),
]


def cv_curve(X, params, n_max=500):
    """返回1～n_max棵树对应的三折平均RMSE（只在生产小时上计算）。"""
    X = X[X["数据集"].isin(["训练集", "验证集"]) & (X[OFF] == 0)]
    sampling = min(params["subsample"], params["colsample_bytree"]) < 1
    seeds = (42, 43, 44) if sampling else (42,)   # 有随机采样时取3个种子的平均，减小偶然性
    curves = []
    for end, a, b in FOLDS:
        dtr, dva = to_dmatrix(X.loc[:end]), to_dmatrix(X.loc[a:b])
        one = []
        for sd in seeds:
            log = {}
            xgb.train({**params, "seed": sd}, dtr, n_max, evals=[(dva, "v")],
                      evals_result=log, verbose_eval=False)
            one.append(log["v"]["rmse"])
        curves.append(np.mean(one, axis=0))
    return np.mean(curves, axis=0)


def tune(X):
    """按“树的结构—采样率—正则化系数—学习率”的顺序逐步搜索。"""
    p = {**PARAMS, "max_depth": 4, "min_child_weight": 12, "subsample": 1.0,
         "colsample_bytree": 1.0, "reg_lambda": 5, "reg_alpha": 0, "learning_rate": 0.05}
    steps = [
        ("树的结构", {"max_depth": [2, 3, 4, 5, 6, 8], "min_child_weight": [1, 5, 12, 30, 50]}),
        ("采样率", {"subsample": [0.6, 0.8, 1.0], "colsample_bytree": [0.6, 0.8, 1.0]}),
        ("正则化系数", {"reg_lambda": [1, 5, 10, 20], "reg_alpha": [0, 1, 10]}),
        ("学习率", {"learning_rate": [0.02, 0.03, 0.05, 0.1]}),
    ]
    logs = []
    for name, grid in steps:
        best = None
        for values in itertools.product(*grid.values()):
            q = {**p, **dict(zip(grid, values))}
            c = cv_curve(X, q)
            n = int(c.argmin()) + 1
            logs.append({"步骤": name, **{k: q[k] for k in list(PARAMS)[2:9]}, "最优树数": n, "平均RMSE": c[n - 1]})
            if best is None or c[n - 1] < best[0]:
                best = (c[n - 1], q, n)
        p = best[1]
        print(f"{name}: 选定 { {k: p[k] for k in grid} }，树数 {best[2]}，平均RMSE {best[0]:.1f} kW", flush=True)
    return p, best[2], pd.DataFrame(logs)


# ---------------------------------------------------------------- 6. 主程序
def main():
    OUT.mkdir(exist_ok=True)
    PARAMS_FILE.parent.mkdir(exist_ok=True)
    X = build_features(*read_load())
    print("样本数：", X["数据集"].value_counts().to_dict())

    params, n_trees = PARAMS, N_TREES
    if "--tune" in sys.argv:
        params, n_trees, log = tune(X)
        log.to_csv(OUT / "day_ahead_tuning.csv", index=False)
        PARAMS_FILE.write_text(json.dumps(dict(params=params, n_trees=n_trees, seed=SEED), indent=1) + "\n", encoding="utf-8", newline="\n")

    fitted = fit(X[X["数据集"] == "训练集"], params, n_trees)     # 只用训练集训练
    X["forecast_kw"] = predict(fitted, X)
    rows = {k: score(X.loc[X["数据集"] == k, TARGET], X.loc[X["数据集"] == k, "forecast_kw"]) for k in SPLIT}
    print(pd.DataFrame(rows).T.round(3).to_string())
    json.dump({k: {a: round(float(b), 4) for a, b in v.items()} for k, v in rows.items()},
              open(OUT / "day_ahead_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    X[[TARGET, "forecast_kw"]].to_csv(OUT / "day_ahead_forecast.csv", float_format="%.3f")
    fitted[0].save_model(HERE / "model" / "day_ahead.json")
    (HERE / "model" / "meta.json").write_text(json.dumps({"stop_mean_kw": float(fitted[1])}) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
