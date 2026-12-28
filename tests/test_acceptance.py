"""两组验收检查。也可以单独运行，会逐项打印结果：
    python -m tests.acceptance.check_reference_numbers    和回归基准逐项比较
    python -m tests.acceptance.check_workflow             需求响应全流程（不连接大模型）
"""
from tests.acceptance import check_reference_numbers, check_workflow


def test_reference_numbers():
    assert check_reference_numbers.main() == 0


def test_workflow():
    assert check_workflow.main() == 0
