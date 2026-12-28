"""读取 LightGBM、XGBoost 训练好的树模型文件，用 numpy 计算预测值。

平台只使用模型，不训练，所以不需要安装这两个库。好处是安装小，而且避开它们在 Windows 上和 PyTorch 同时使用时，
多线程运行库互相冲突造成的崩溃。计算结果与原库一致，见 tests/test_model_equivalence.py。
"""
import json
from pathlib import Path

import numpy as np


class _树组:
    """把所有树的节点排成 [树, 节点] 的表，一次算完全部样本。叶子的左右子节点指向自己。"""

    def __init__(self, 树, 类型):
        n = max(len(t["特征"]) for t in 树)
        表 = lambda k, 型: np.array([np.r_[t[k], np.zeros(n - len(t[k]), 型)] for t in 树], 型)
        self.特征, self.左, self.右, self.缺省左, self.缺当零 = (表(k, int) for k in ("特征", "左", "右", "缺省左", "缺当零"))
        self.阈, self.值 = 表("阈", 类型), 表("值", 类型)
        self.深, self.类型 = max(t["深"] for t in 树), 类型

    def 叶值(self, X, 含等号):
        """返回 [样本, 树]。含等号：特征值等于阈值时走左边（LightGBM），否则走右边（XGBoost）。"""
        X, 树号 = np.asarray(X, self.类型), np.arange(len(self.特征))
        位, 行 = np.zeros((len(X), len(树号)), int), np.arange(len(X))[:, None]
        for _ in range(self.深):
            v = X[行, self.特征[树号, 位]]
            空 = np.isnan(v)
            v = np.where(空 & (self.缺当零[树号, 位] == 1), 0.0, v)
            阈 = self.阈[树号, 位]
            往左 = np.where(np.isnan(v), self.缺省左[树号, 位] == 1, v <= 阈 if 含等号 else v < 阈)
            位 = np.where(往左, self.左[树号, 位], self.右[树号, 位])
        return self.值[树号, 位]


def _深度(左, 右):
    深, 层 = 0, [0]
    while True:
        层 = [c for i in 层 if 左[i] != i for c in (左[i], 右[i])]
        if not 层:
            return 深
        深 += 1


class LightGBM模型:
    """LightGBM 的文本模型。只支持单输出回归和数值特征。"""

    def __init__(self, 文件):
        树 = []
        for 段 in Path(文件).read_text(encoding="utf-8").split("\nTree=")[1:]:
            d = dict(l.split("=", 1) for l in 段.split("\n\n")[0].splitlines()[1:] if "=" in l)
            if d["num_cat"] != "0" or d.get("is_linear", "0") != "0":
                raise ValueError("不支持类别特征和线性树")
            取 = lambda k, 型: np.array(d.get(k, "").split(), 型)
            叶, 式 = 取("leaf_value", float), 取("decision_type", int)
            m, 缺 = len(叶) - 1, (式 >> 2) & 3                      # m 个分裂节点；缺失处理 0=当作零 2=按缺省方向
            if (缺 == 1).any():
                raise ValueError("不支持把零当作缺失值")
            全, 自 = m + len(叶), np.arange(m, m + len(叶))
            指 = lambda a: np.where(a >= 0, a, m + ~a)              # 负数表示叶子，换成排在后面的编号
            左, 右 = np.r_[指(取("left_child", int)), 自], np.r_[指(取("right_child", int)), 自]
            补 = lambda a: np.r_[a, np.zeros(全 - m, a.dtype)]
            树.append(dict(特征=补(取("split_feature", int)), 阈=补(取("threshold", float)), 左=左, 右=右, 缺省左=补((式 >> 1) & 1),
                          缺当零=补((缺 == 0).astype(int)), 值=np.r_[np.zeros(m), 叶], 深=_深度(左, 右)))
        self.组 = _树组(树, float)

    def predict(self, X):
        return self.组.叶值(X, True).sum(axis=1)


class XGBoost模型:
    """XGBoost 的 JSON 模型。只支持平方误差回归和数值特征。按 XGBoost 的做法用单精度比较。"""

    def __init__(self, 文件):
        l = json.loads(Path(文件).read_text(encoding="utf-8"))["learner"]
        if l["objective"]["name"] != "reg:squarederror" or l["gradient_booster"]["name"] != "gbtree":
            raise ValueError("只支持平方误差回归的 gbtree 模型")
        self.基, 树 = float(l["learner_model_param"]["base_score"].strip("[]")), []
        for t in l["gradient_booster"]["model"]["trees"]:
            if any(t["split_type"]):
                raise ValueError("不支持类别特征")
            左, 右, 自 = np.array(t["left_children"]), np.array(t["right_children"]), np.arange(len(t["left_children"]))
            叶, 条 = 左 < 0, np.array(t["split_conditions"], np.float32)
            左, 右 = np.where(叶, 自, 左), np.where(叶, 自, 右)
            树.append(dict(特征=np.where(叶, 0, t["split_indices"]), 阈=条, 左=左, 右=右, 缺省左=np.array(t["default_left"], int),
                          缺当零=np.zeros(len(自), int), 值=np.where(叶, 条, 0), 深=_深度(左, 右)))          # 叶子的 split_conditions 存的是叶值
        self.组 = _树组(树, np.float32)

    def predict(self, X):
        叶 = self.组.叶值(X, False)
        和 = np.full(len(叶), self.基, np.float32)
        for k in range(叶.shape[1]):                    # 与原库相同：单精度，逐棵累加
            和 += 叶[:, k]
        return 和
