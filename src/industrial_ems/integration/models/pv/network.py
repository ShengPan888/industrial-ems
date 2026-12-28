"""CNN-LSTM 的前向计算，用 numpy 实现。网络结构和训练见 training/pv/day_ahead/model.py。"""
import numpy as np


def _卷积(x, 权, 偏):
    """x [样本, 通道, 时刻]，两端补零，长度不变。"""
    k = 权.shape[2]
    窗 = np.lib.stride_tricks.sliding_window_view(np.pad(x, ((0, 0), (0, 0), (k // 2, k // 2))), k, axis=2)
    return np.einsum("nitk,oik->not", 窗, 权) + 偏[None, :, None]


def _归一(x, w, 层):
    取 = lambda k: w[f"{层}.{k}"][None, :, None]
    return (x - 取("running_mean")) / np.sqrt(取("running_var") + 1e-5) * 取("weight") + 取("bias")


def _lstm(x, w, 层):
    """x [样本, 时刻, 特征]。四个门依次为输入、遗忘、候选、输出，与 PyTorch 的排列相同。"""
    Wi, Wh, b = w[f"{层}.weight_ih_l0"], w[f"{层}.weight_hh_l0"], w[f"{层}.bias_ih_l0"] + w[f"{层}.bias_hh_l0"]
    n = len(b) // 4
    h, c, 出 = np.zeros((len(x), n)), np.zeros((len(x), n)), []
    s = lambda a: 1 / (1 + np.exp(-a))
    for t in range(x.shape[1]):
        i, f, g, o = np.split(x[:, t] @ Wi.T + h @ Wh.T + b, 4, axis=1)
        c = s(f) * c + s(i) * np.tanh(g)
        h = s(o) * np.tanh(c)
        出.append(h)
    return np.stack(出, axis=1)


def 前向(w, x):
    """w：权重；x [样本, 24, 14]，已标准化。返回 [样本, 24]，是按容量缩放的出力。"""
    x = np.asarray(x, float).transpose(0, 2, 1)
    for 卷, 归 in (("conv.0", "conv.1"), ("conv.3", "conv.4")):
        x = np.maximum(_归一(_卷积(x, w[f"{卷}.weight"], w[f"{卷}.bias"]), w, 归), 0)
    x = _lstm(_lstm(x.transpose(0, 2, 1), w, "lstm1"), w, "lstm2")
    return (x @ w["head.weight"].T + w["head.bias"])[..., 0]
