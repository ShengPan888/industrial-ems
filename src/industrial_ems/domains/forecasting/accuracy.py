"""预测精度指标。"""
import numpy as np


def 精度(预, 实):
    e = np.asarray(预, float) - np.asarray(实, float)
    a = np.asarray(实, float)
    return dict(MAE=float(np.abs(e).mean()), RMSE=float(np.sqrt((e ** 2).mean())), R2=float(1 - (e ** 2).sum() / ((a - a.mean()) ** 2).sum()), 点数=len(a))
