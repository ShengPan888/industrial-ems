"""需求响应流程图：用LangGraph把两个agent、优化计算和人工确认串起来。

读邀约 → 核对邀约 → 等待预测发布（23日18:00）→ 初步方案 → 写现场说明 → 读说明 → 主管确认 → 重新计算 → 说明方案
→ 负责人决定 → 等待响应日（24日0:00）→ 日内执行 → 确认核算（25日8:30）
流程走到要人处理、或要等时间的地方就暂停。
"""
from dataclasses import asdict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from ...core.contracts import 现场限制, 进度, 邀约
from ...core.errors import 输入有误
from ...core.project.clock import 加分, 应邀结果, 日终
from ...inference.agents import dr_agent as 需求响应agent, load_agent as 负荷agent
from ...inference.dispatch import 计算方案
from .forms import 建邀约, 转普通


def _记(时刻, 谁, 做了什么):
    return [dict(时间=时刻, 谁=谁, 事=做了什么)]


# ---------------------------------------------------------------- 各步骤
def 读邀约(s):
    r = 需求响应agent.读邀约(s["原文"])
    if not r["是邀约"]:
        return dict(解析=r, 状态="结束：不是需求响应邀约", 记录=_记(s["时刻"], "系统", "内容不是需求响应邀约"))
    if not r["需要人工"]:
        try:
            建邀约(r["字段"])
        except 输入有误 as e:
            r.update(需要人工=True, 提示=str(e))
    return dict(解析=r, 状态="已接收邀约", 记录=_记(s["时刻"], "系统", "接收邀约，整理邀约要点"))


def 核对邀约(s):
    答 = interrupt("核对邀约")
    if 答.get("重读"):
        return dict(状态="重读", 时刻=答["时刻"])
    r, 改 = 转普通(s["解析"]), []
    for k, v in 答["字段"].items():
        if v != r["字段"][k]["值"] or r["字段"][k]["状态"] != "已核对":
            改.append(r["字段"][k]["名称"])
            r["字段"][k].update(值=v, 状态="人工填写", 问题="")
    r.update(提示="邀约要点已确认。", 需要人工=False)
    return dict(解析=r, 邀约=asdict(建邀约(r["字段"])), 状态="邀约已登记", 时刻=答["时刻"],
                记录=_记(答["时刻"], 答["人"], "核对并登记邀约" + ("，补充：" + "、".join(改) if 改 else "")))


def 等待预测(s):
    答 = interrupt("等待预测发布")
    return dict(时刻=答["时刻"], 记录=_记(答["时刻"], "系统", "发布9月24日光伏、负荷日前预测和基线负荷"))


def 初步方案(s):
    r = 转普通(计算方案(邀约(**s["邀约"]), 做日内=False))
    return dict(初步方案=r, 方案=r, 限制=asdict(现场限制()), 状态="待生产确认" if r["可以参与"] else "可削减功率不足",
                记录=_记(s["时刻"], "系统", "计算各时段可削减功率" + ("" if r["可以参与"] else "，低于邀约下限")))


def 写现场说明(s):
    答 = interrupt("写现场说明")
    return dict(现场说明=答["说明"], 状态="收到生产说明", 时刻=答["时刻"], 记录=_记(答["时刻"], 答["人"], "生产说明：" + (答["说明"].strip() or "无生产限制")))


def 读说明(s):
    return dict(读懂=转普通(负荷agent.读说明(s["现场说明"], s["初步方案"]["能力"])), 状态="待生产主管确认")


def 主管确认(s):
    答 = interrupt("主管确认")
    if 答.get("重写"):
        return dict(状态="重写", 时刻=答["时刻"])
    上限 = {k: float(v) for k, v in 答["最大削减"].items() if v is not None}
    写 = "，".join(f"{t}:00—{int(t) + 1}:00" + (f"最多响应{v:g} kW" if v else "不参与响应") for t, v in 上限.items())
    写 = "；".join(x for x in (写, "，".join(f"{t}:00—{int(t) + 1}:00{'、'.join(v)}不参与" for t, v in 答["停用"].items()), 答.get("核实") or "") if x) or "响应时段内无生产限制"
    return dict(限制=dict(最大削减=上限, 说明=s["现场说明"].strip(), 停用=答["停用"]), 状态="生产已确认", 时刻=答["时刻"], 记录=_记(答["时刻"], 答["人"], "生产确认：" + 写))


def 重新计算(s):
    限 = 现场限制.从记录(s["限制"])
    r, 刻 = 转普通(计算方案(邀约(**s["邀约"]), 限, 做日内=False)), 加分(s["时刻"], 2)
    事 = f"编制9月24日日前方案，预计响应收益{r['日前']['预计响应收益']:.1f}元" if r["可以参与"] else "编制9月24日日前方案，可削减功率低于邀约下限"
    return dict(方案=r, 状态="日前方案已编制", 时刻=刻, 记录=_记(刻, "系统", 事))


def 说明方案(s):
    return dict(说明=需求响应agent.说明方案(s["初步方案"], s["方案"]), 状态="待审批")


def 负责人决定(s):
    答 = interrupt("负责人决定")
    事 = {"参与": "同意参与，提交应邀反馈", "不参与": "不参与本次需求响应", "退回": "退回生产重新确认"}[答["决定"]] + (f"。意见：{答['意见']}" if 答["意见"] else "")
    return dict(决定=答, 状态={"参与": "已提交应邀反馈", "不参与": "结束：不参与", "退回": "退回"}[答["决定"]], 时刻=答["时刻"], 记录=_记(答["时刻"], 答["人"], 事))


def 等待响应日(s):
    答 = interrupt("等待响应日")
    return dict(时刻=答["时刻"], 状态="响应日运行", 记录=_记(应邀结果, "虚拟电厂聚合商", "确认应邀结果") + _记(答["时刻"], "系统", "开始日内滚动优化"))


def 日内执行(s):
    限 = 现场限制.从记录(s["限制"])
    r = 转普通(计算方案(邀约(**s["邀约"]), 限, 做日内=True))
    if r["日前"]["协议响应量"] != s["方案"]["日前"]["协议响应量"]:
        raise RuntimeError("执行时的方案和批准的方案不一致，已停止")
    return dict(结果=dict(执行=r["执行"], 检查=r["检查"]))


def 确认核算(s):
    答 = interrupt("确认核算")
    return dict(状态="结束：已完成核算", 时刻=答["时刻"], 核算人=答["人"],
                记录=_记(日终, "系统", "9月24日运行结束，响应执行完成") + _记(答["时刻"], 答["人"], f"确认核算结果，响应收益{s['结果']['执行']['响应收益']:.1f}元"))


def 建图():
    g = StateGraph(进度)
    for f in (读邀约, 核对邀约, 等待预测, 初步方案, 写现场说明, 读说明, 主管确认, 重新计算, 说明方案, 负责人决定, 等待响应日, 日内执行, 确认核算):
        g.add_node(f.__name__, f)
    g.add_edge(START, "读邀约")
    g.add_conditional_edges("读邀约", lambda s: "核对邀约" if s["解析"]["是邀约"] else END, ["核对邀约", END])
    g.add_conditional_edges("核对邀约", lambda s: "读邀约" if s["状态"] == "重读" else "等待预测", ["读邀约", "等待预测"])
    g.add_edge("等待预测", "初步方案")
    # 没有生产限制时也达不到邀约下限，不必再问生产，直接交负责人
    g.add_conditional_edges("初步方案", lambda s: "写现场说明" if s["初步方案"]["可以参与"] else "说明方案", ["写现场说明", "说明方案"])
    g.add_edge("写现场说明", "读说明")
    g.add_edge("读说明", "主管确认")
    g.add_conditional_edges("主管确认", lambda s: "写现场说明" if s["状态"] == "重写" else "重新计算", ["写现场说明", "重新计算"])
    g.add_edge("重新计算", "说明方案")
    g.add_edge("说明方案", "负责人决定")
    g.add_conditional_edges("负责人决定", lambda s: {"参与": "等待响应日", "不参与": END, "退回": "写现场说明"}[s["决定"]["决定"]], ["等待响应日", "写现场说明", END])
    g.add_edge("等待响应日", "日内执行")
    g.add_edge("日内执行", "确认核算")
    g.add_edge("确认核算", END)
    return g
