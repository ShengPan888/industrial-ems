"""爬坡诊断：找出功率升得最快和降得最快的时段。"""
import numpy as np


def 时段名(i, h=1):
    t = lambda k: f"{int(k * h)}:{int(round(k * h * 60)) % 60:02d}"
    return f"{t(i)}—{t(i + 1)}"


def 爬坡(a, h=1):
    """相邻两个时段的功率变化，返回升得最快和降得最快的位置。"""
    d = np.diff(a)
    写 = lambda i: dict(从=时段名(i, h), 到=时段名(i + 1, h), 变化=float(d[i]), 前=float(a[i]), 后=float(a[i + 1]), 序=i + 1)
    return 写(int(d.argmax())), 写(int(d.argmin()))
