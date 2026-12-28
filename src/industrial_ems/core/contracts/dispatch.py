"""调度计算的输入：需求响应邀约和生产限制。"""
import math
from dataclasses import dataclass, field

from ..errors import 输入有误
from ..project.clock import 算例日


@dataclass
class 邀约:
    """优化模型需要的邀约参数。默认值是示例算例。"""
    响应日: str = 算例日
    开始: int = 14              # 14表示14:00
    结束: int = 16              # 16表示16:00，不含16:00以后
    功率上限: float = 200.0      # kW
    功率下限: float = 100.0      # kW
    补偿单价: float = 4.0        # 元/kWh


@dataclass
class 现场限制:
    """生产上的限制。最大削减：键为小时，值为该小时最多能削减多少 kW；没写的小时表示没有额外限制。
    停用：键为小时，值为该小时不能参与的设备。"""
    最大削减: dict = field(default_factory=dict)
    说明: str = ""
    停用: dict = field(default_factory=dict)

    @classmethod
    def 从记录(cls, d):
        """流程里存的是 JSON，小时变成了文字，这里换回整数。"""
        return cls({int(k): v for k, v in d["最大削减"].items()}, d["说明"], {int(k): list(v) for k, v in (d.get("停用") or {}).items()})


def 要数字(x, 名):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise 输入有误(f"{名}必须是数字")
    return float(x)
