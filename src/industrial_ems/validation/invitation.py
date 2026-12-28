"""邀约参数检查。"""
from ..core.contracts import 要数字
from ..core.errors import 输入有误
from ..core.project.clock import 算例日


def 检查邀约(y):
    if y.响应日 != 算例日:
        raise 输入有误(f"目前只能计算{算例日}：基线用的5个参考日是按这一天选的")
    for 名 in ("开始", "结束"):
        if isinstance(getattr(y, 名), bool) or not isinstance(getattr(y, 名), int):
            raise 输入有误(f"响应{名}时间必须是整点")
    if not 0 <= y.开始 < y.结束 <= 24:
        raise 输入有误("响应时段不对：开始要早于结束，且在0—24点之间")
    上, 下, 价 = (要数字(getattr(y, 名), 名) for 名 in ("功率上限", "功率下限", "补偿单价"))
    if 下 <= 0 or 上 < 下 or 价 < 0:
        raise 输入有误("功率下限要大于0且不超过功率上限，补偿单价不能为负")
