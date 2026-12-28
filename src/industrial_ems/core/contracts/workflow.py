"""需求响应流程的状态，以及对状态的两个基本判断。"""
import operator
from typing import Annotated, TypedDict


class 进度(TypedDict, total=False):
    原文: str
    时刻: str
    解析: dict
    邀约: dict
    初步方案: dict
    现场说明: str
    读懂: dict
    限制: dict
    方案: dict
    说明: dict
    决定: dict
    结果: dict
    核算人: str
    状态: str
    记录: Annotated[list, operator.add]


def 方案已出(案):
    return bool(案 and 案.get("说明") and 案.get("等待") not in ("写现场说明", "主管确认"))


def 已同意参与(案):
    return bool(案 and (案.get("决定") or {}).get("决定") == "参与" and 案.get("等待") != "负责人决定" and 方案已出(案))
