"""需求响应基线：参考日同一时段负荷的平均值。"""
import numpy as np


def 基线负荷(各日负荷):
    """各日负荷：参考日数×24。返回 24 个小时的基线负荷。"""
    return np.array(各日负荷, float).mean(axis=0)
