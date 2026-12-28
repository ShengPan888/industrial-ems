"""抽象接口：说明平台需要外部技术提供什么。

具体实现在 integration 层。想换预测模型、求解器或大模型，照这里的接口写一个新实现即可；
tests/test_architecture.py 会检查现有实现是否满足接口。
"""
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class 预测模型(Protocol):
    """光伏或负荷预测。功率单位 kW，时间为时段起点。"""

    def day_ahead(self, date) -> Any:
        """次日 24 个小时。"""

    def intraday(self, issue_time) -> Any:
        """某个整刻钟起报，未来 4 h，每步 15 min。"""

    def intraday_day(self, date) -> Any:
        """当天 96 次起报，96×16。"""

    def info(self) -> dict:
        """名称、版本、可预测日期。"""


@runtime_checkable
class 调度求解器(Protocol):
    def 解日前(self, 光伏, 负荷, 购电价, P, DR上限=None, dt=1.0, 设备=None) -> dict:
        """日前优化。"""

    def 滚动优化(self, 光伏预测阵, 负荷预测阵, 价15, 计划, P, lamP=None, lamE=None, 种子=0, 方向=1) -> dict:
        """日内 96 次滚动优化。"""

    def 窗口计划(self, 光伏预测, 负荷预测, 价, G参考, E末参考, 到日末, E当前, P, lamP, lamE) -> dict:
        """单独一次滚动优化给出的未来 4 h 计划。"""


@runtime_checkable
class 语言模型(Protocol):
    def 问(self, 用途, 系统, 用户) -> dict:
        """返回 JSON 对象；失败时抛出 大模型失败。"""


@runtime_checkable
class 检索器(Protocol):
    def 检索(self, 问, 数=5) -> list:
        """返回最相关的原文片段。"""
