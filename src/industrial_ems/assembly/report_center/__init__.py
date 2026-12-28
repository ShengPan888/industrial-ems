"""报告中心：按类型预览或生成报告。增加新报告时在这里登记。"""
from ...core.errors import 输入有误
from ...reporting import 响应核算单, 应邀决策单

报告类型 = {"decision": 应邀决策单, "settle": 响应核算单}


def _找(类型):
    if 类型 not in 报告类型:
        raise 输入有误("没有这种报告")
    return 报告类型[类型]


def 预览(类型, 案):
    return _找(类型)(案, 只看=True)


def 生成(类型, 案):
    """生成 Word，返回路径。"""
    return _找(类型)(案)
