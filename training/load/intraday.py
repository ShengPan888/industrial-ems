"""
负荷超短期（日内）预测
================================================
做什么：每15 min起报一次，预测未来4 h共16个时段的负荷，供日内滚动优化使用。
怎么做：16个提前时间各训练一个XGBoost模型，预测“未来负荷 - 当前负荷”的变化量，
        再加上当前负荷，得到负荷预测值。

运行方法（需与 day_ahead.py 放在同一文件夹）：
    python intraday.py           用选定的超参数训练并预测（约1 min）
    python intraday.py --tune    重新做一遍超参数搜索（耗时较长）
结果保存在 output 文件夹，不影响平台使用的模型。

时间约定（很重要）：
    时间戳均为时段起点。起报时刻为14:00时，当前负荷是13:45—14:00的负荷，
    第1步预测14:00—14:15，第16步预测17:45—18:00。
"""
import sys
import json
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

sys.path.insert(0, str(Path(__file__).resolve().parent))    # 保证能找到同文件夹的代码
import day_ahead as st          # 引用短期预测代码，用来生成“日前预测负荷”

# ---------------------------------------------------------------- 1. 路径与常量
HERE = Path(__file__).resolve().parent
DATA15 = HERE.parent / "data" / "load_quarter.csv"
OUT = HERE / "output"

STEPS = 16            # 预测16步，每步15 min，共4 h
CAP = 24              # 工况切换时长的上限：24个时段，即6 h

# 16项输入特征。注意：先后顺序不要改动，否则结果会有细微差别。
FEATURES = [
    "当前负荷_kW",               # 起报前最近一个已结束时段的负荷
    "前15min负荷差_kW",          # 15 min前的负荷 - 当前负荷
    "前30min负荷差_kW",
    "前45min负荷差_kW",
    "前1h负荷差_kW",
    "近4h平均负荷_kW",
    "近4h负荷标准差_kW",
    "近期生产负荷水平_kW",        # 起报前最近96个生产时段（24 h）的平均负荷
    "前一日同期负荷_kW",          # 目标时段前24 h的负荷
    "前一日负荷变化量_kW",        # 前一日对应两个时段的负荷之差
    "日前预测负荷_kW",           # 对目标时段的短期预测
    "日前预测变化量_kW",          # 短期预测在目标时段与当前时段的差值
    "最近日前预测误差_kW",        # 当前负荷 - 对应的短期预测
    "距上次工况切换时长_h",
    "距下次工况切换时长_h",
    "小时",
]

# 超参数：由 --tune 搜索得到，存在 model/intraday_params.json，16个模型共用，树的数量各步不同
PARAMS_FILE = HERE / "model" / "intraday_params.json"
PARAMS = {
    "objective": "reg:squarederror", "tree_method": "hist", "max_depth": 4, "min_child_weight": 50, "subsample": 0.8,
    "colsample_bytree": 0.8, "reg_lambda": 5, "reg_alpha": 0, "learning_rate": 0.05, "eval_metric": "mae", "nthread": 2, "seed": 42,
}
N_TREES = {h: 100 for h in range(1, STEPS + 1)}
if PARAMS_FILE.exists():
    _存 = json.loads(PARAMS_FILE.read_text(encoding="utf-8"))
    PARAMS, N_TREES = _存["params"], {int(k): v for k, v in _存["n_trees"].items()}


# ---------------------------------------------------------------- 2. 读数据
def read_load15():
    df = pd.read_csv(DATA15, parse_dates=["timestamp"])
    assert len(df) == 35040, "15 min数据应为35040行"
    return pd.DatetimeIndex(df["timestamp"]), df["load_kw"].to_numpy(float), df["stopped"].to_numpy(bool)


# ---------------------------------------------------------------- 3. 生成日前预测负荷
def day_ahead_series(X):
    """
    训练集：按月递进生成。预测某月时，只用该月之前的数据训练，
            避免训练集里的日前预测“见过答案”。
    验证集、测试集：用的最终模型（只用训练集训练）。
    """
    train = X[X["数据集"] == "训练集"]
    parts = []
    for a in pd.date_range("2026-01-01", "2026-07-01", freq="MS"):
        b = min(a + pd.offsets.MonthBegin(1), pd.Timestamp("2026-07-15"))
        fitted = st.fit(train[train.index < a - pd.Timedelta(days=1)])
        part = X[(X.index >= a) & (X.index < b)]
        parts.append(pd.Series(st.predict(fitted, part), part.index))
    rest = X[X.index >= pd.Timestamp("2026-07-15")]
    parts.append(pd.Series(st.predict(st.fit(train), rest), rest.index))
    return pd.concat(parts)


# ---------------------------------------------------------------- 4. 构造特征
class FeatureBuilder:
    def __init__(self, time, load, off, day_ahead):
        self.t, self.y, self.off = time, load, off
        # 小时预测值在该小时的4个时段内取相同值
        self.da = day_ahead.reindex(time.floor("h")).to_numpy()
        prod = np.flatnonzero(~off)                                   # 所有生产时段的位置
        self.n_prod = np.searchsorted(prod, np.arange(len(load) + 1))  # 每个时刻之前的生产时段数
        self.cum = np.r_[0, np.cumsum(load[prod])]                    # 生产负荷累计值，用来快速求平均

    def make(self, g, h):
        """g：目标时段的位置；h：提前步数。起报时刻的位置为 g-h+1，当前时段为 g-h。"""
        y, off, da = self.y, self.off, self.da
        now = g - h                                       # 当前时段（已结束）
        window = y[now[:, None] - np.arange(16)]          # 当前时段及之前共16个时段，即近4 h
        cur = window[:, 0]
        k = self.n_prod[now + 1]
        level = (self.cum[k] - self.cum[k - 96]) / 96     # 近期生产负荷水平

        # 目标时段距上次、下次工况切换的时长，来自生产计划，上限6 h
        since, until = np.full(len(g), CAP, float), np.full(len(g), CAP, float)
        for d in range(CAP, 0, -1):
            since = np.where(off[g - d] != off[g], d, since)
            until = np.where(off[np.minimum(g + d, len(y) - 1)] != off[g], d, until)

        return np.column_stack([
            cur,
            window[:, 1] - cur, window[:, 2] - cur, window[:, 3] - cur, window[:, 4] - cur,
            window.mean(1), window.std(1),
            level,
            y[g - 96],
            y[g - 96] - y[g - h - 96],
            da[g],
            da[g] - da[now],
            cur - da[now],
            since / 4, until / 4,
            self.t.hour[g],
        ]).astype(float)


def rows_between(time, a, b):
    """返回日期a至b（含）所有时段的位置。"""
    return np.arange(time.searchsorted(pd.Timestamp(a)),
                     time.searchsorted(pd.Timestamp(b) + pd.Timedelta(days=1)))


# ---------------------------------------------------------------- 5. 超参数搜索（可选）
def fold_rows(time):
    """三折时间递进验证，测试集不参与。"""
    r = lambda a, b: rows_between(time, a, b)
    return [(r("2026-01-02", "2026-04-29"), r("2026-05-01", "2026-06-14")),
            (r("2026-01-02", "2026-06-13"), r("2026-06-15", "2026-07-13")),
            (r("2026-01-02", "2026-07-14"), r("2026-07-16", "2026-09-07"))]


def make_folds(fb, h):
    return [tuple(xgb.DMatrix(fb.make(g, h), fb.y[g] - fb.y[g - h]) for g in f) for f in fold_rows(fb.t)]


def cv(folds, params, n_max=500):
    """返回（最低平均MAE，对应的树的数量）。"""
    total = np.zeros(n_max)
    for dtr, dva in folds:
        log = {}
        xgb.train(params, dtr, n_max, evals=[(dva, "v")], evals_result=log, verbose_eval=False)
        total += np.array(log["v"]["mae"]) / len(folds)
    return total.min(), int(total.argmin()) + 1


def tune(fb):
    """在提前15 min、1 h、2 h、4 h四个代表步上搜索公共超参数，再逐步确定树的数量。"""
    p = {**PARAMS, "max_depth": 4, "min_child_weight": 50, "subsample": 0.8, "colsample_bytree": 0.8,
         "reg_lambda": 5, "reg_alpha": 0, "learning_rate": 0.05}
    steps = [
        ("损失函数", {"objective": ["reg:squarederror", "reg:absoluteerror"]}),
        ("树的结构", {"max_depth": [3, 4, 5, 6], "min_child_weight": [10, 30, 50, 150]}),
        ("采样率", {"subsample": [0.6, 0.8, 1.0], "colsample_bytree": [0.6, 0.8, 1.0]}),
        ("正则化系数", {"reg_lambda": [1, 5, 20], "reg_alpha": [0, 1, 10]}),
        ("学习率", {"learning_rate": [0.03, 0.05, 0.1]}),
    ]
    folds = {h: make_folds(fb, h) for h in (1, 4, 8, 16)}
    logs = []
    for name, grid in steps:
        best = None
        for values in itertools.product(*grid.values()):
            q = {**p, **dict(zip(grid, values))}
            m = np.mean([cv(f, q)[0] for f in folds.values()])
            logs.append({"步骤": name, **{k: q[k] for k in ("objective", "max_depth", "min_child_weight", "subsample",
                         "colsample_bytree", "reg_lambda", "reg_alpha", "learning_rate")}, "平均MAE": m})
            if best is None or m < best[0] - 1e-9:
                best = (m, q)
        p = best[1]
        print(f"{name}: 选定 { {k: p[k] for k in grid} }，平均MAE {best[0]:.2f} kW", flush=True)
    n_trees = {h: cv(folds.get(h) or make_folds(fb, h), p)[1] for h in range(1, STEPS + 1)}
    return p, n_trees, pd.DataFrame(logs)


# ---------------------------------------------------------------- 6. 主程序
def main():
    OUT.mkdir(exist_ok=True)
    X = st.build_features(*st.read_load(), keep_boundary=True)
    time, load, off = read_load15()
    fb = FeatureBuilder(time, load, off, day_ahead_series(X))

    split = {"训练集": rows_between(time, "2026-01-02", "2026-07-14"),
             "验证集": rows_between(time, "2026-07-16", "2026-09-07"),
             "测试集": rows_between(time, "2026-09-08", "2026-11-01")}
    train, allrows = split["训练集"], np.concatenate(list(split.values()))

    params, n_trees = PARAMS, N_TREES
    if "--tune" in sys.argv:
        params, n_trees, log = tune(fb)
        log.to_csv(OUT / "intraday_tuning.csv", index=False)
        PARAMS_FILE.write_text(json.dumps(dict(params=params, n_trees=n_trees), indent=1) + "\n", encoding="utf-8", newline="\n")

    P = pd.DataFrame({"目标时段起点": time[allrows], "数据集": np.repeat(list(split), [len(v) for v in split.values()]),
                      "负荷_kW": load[allrows], "短期预测_kW": fb.da[allrows]})
    for h in range(1, STEPS + 1):
        dtrain = xgb.DMatrix(fb.make(train, h), load[train] - load[train - h])       # 目标为负荷变化量
        model = xgb.train(params, dtrain, n_trees[h])
        change = model.predict(xgb.DMatrix(fb.make(allrows, h)))
        P[f"提前{15 * h}min_kW"] = np.clip(load[allrows - h] + change, 0, None)      # 加回当前负荷
        model.save_model(HERE / "model" / f"intraday_{h:02d}.json")

    # ---- 测试集精度
    T = P[P["数据集"] == "测试集"]
    cols = [f"提前{15 * h}min_kW" for h in range(1, STEPS + 1)]
    res = {"短期预测": st.score(T["负荷_kW"], T["短期预测_kW"])}
    res.update({c[:-3]: st.score(T["负荷_kW"], T[c]) for c in cols})
    res["16个时段合计"] = st.score(np.tile(T["负荷_kW"], STEPS), T[cols].to_numpy().T.ravel())
    print(pd.DataFrame(res).T[["RMSE/kW", "MAE/kW", "R2"]].round(3).to_string())

    json.dump({k: {a: round(float(b), 4) for a, b in v.items()} for k, v in res.items()},
              open(OUT / "intraday_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
