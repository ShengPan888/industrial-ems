"""训练 16 个 LightGBM 模型，每个预测步长一个。
运行：python train.py      存入 model/，之后要接着运行 python weights.py 确定加权权重。"""
import json
import warnings

import lightgbm as lgb

import config as C
from data import PVData

warnings.filterwarnings("ignore")        # 屏蔽新版 LightGBM 的参数更名提示，不影响结果


def main():
    d = PVData()
    print("防泄漏检查通过：", d.check_leakage())
    C.MODEL_DIR.mkdir(exist_ok=True)
    info = {}
    for h in range(1, C.H + 1):
        f, y, tr, va = d.samples(h)
        best = None
        for g in C.GRID:                                       # 逐组尝试候选超参数
            m = lgb.LGBMRegressor(objective="regression", n_estimators=C.MAX_TREES, random_state=C.SEED, n_jobs=2, verbose=-1, **g)
            m.fit(f.loc[tr], y[tr], eval_set=[(f.loc[va], y[va])], eval_metric="rmse",
                  callbacks=[lgb.early_stopping(C.STOP_ROUNDS, verbose=False)])
            rmse = m.best_score_["valid_0"]["rmse"]
            if best is None or rmse < best[0]:                 # 只按验证集误差选择，测试集不参与
                best = (rmse, g, m)
        rmse, g, m = best
        m.booster_.save_model(str(C.MODEL_DIR / f"h{h:02d}.txt"), num_iteration=m.best_iteration_)
        info[h] = dict(g, n_trees=m.best_iteration_, val_rmse_daylight=round(rmse, 2), n_train=int(tr.sum()), n_val=int(va.sum()))
        print(f"第 {h:2d} 步  叶子数 {g['num_leaves']:2d}  学习率 {g['learning_rate']}  树 {m.best_iteration_:3d} 棵  验证集白昼 RMSE {rmse:.2f} kW")
    (C.MODEL_DIR / "training_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
