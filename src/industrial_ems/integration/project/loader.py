"""加载示例园区的数据，并核对版本。"""
from functools import lru_cache

from ..datasource import 数据包


@lru_cache(maxsize=1)
def 数据():
    """读取算例数据，并核对是不是仓库发布的那一版。不是就停下，不往下算。"""
    D = 数据包()
    if 不符 := D.核对():
        raise RuntimeError("数据和仓库里的参考版本不一致，不符项：" + "、".join(不符))
    return D
