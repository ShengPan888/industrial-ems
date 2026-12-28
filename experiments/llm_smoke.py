"""连接DeepSeek，试测27道题：读邀约5道、读生产说明10道、能源助手8道、政策标准查询4道。这是开发时的小检查，正式对比试验见 run.py。结果存到 runtime 文件夹。"""
import csv
import sys
from datetime import datetime
from pathlib import Path

from industrial_ems.assembly.energy_assistant import assistant as 能源助手, policy as 政策查询
from industrial_ems.core.project.paths import 运行目录
from industrial_ems.inference.agents import dr_agent as 需求响应agent, load_agent as 负荷agent
from industrial_ems.domains.forecasting import 爬坡
from industrial_ems.inference.dispatch import 不参与, 计算方案, 评估能力
from industrial_ems.inference.forecasting import 当天数据
from industrial_ems.integration.llm import deepseek as 大模型

题目 = Path(__file__).resolve().parent / "smoke_invitations"

标准 = dict(响应日="2026-09-24", 开始="14:00", 结束="16:00", 功率下限=100, 功率上限=200, 补偿单价=4)
邀约题 = {"1_正常邀约": 标准, "2_口语通知": 标准, "3_缺少补偿单价": 标准 | {"补偿单价": None}, "4_要求超出能力": 标准 | {"功率下限": 300, "功率上限": 500}}
半 = "一半"
# 现场说明：(原话, 应得的限制, 是否应该追问)
现场题 = [("15:00以后不能削减", {15: 0}, False), ("下午三点以后要赶一批货，用电不能减", {15: 0}, False),
        ("今天下午都不能停", {14: 0, 15: 0}, False), ("最多只能削减120千瓦", {14: 120, 15: 120}, False),
        ("下午只能削减一半", {14: 半, 15: 半}, False), ("上午不能停，下午没问题", {}, False),
        ("下午3点半以后空调要保证，不能削减", {15: 0}, False), ("没有限制，都可以", {}, False),
        ("注塑线下午赶货，不能停", None, True), ("尽量少停一点吧", None, True)]


def main():
    if not 大模型.读密钥():
        print("还没有填写密钥。请设置环境变量 DEEPSEEK_API_KEY，或运行 industrial-ems serve 后在页面右下角点“设置”填入。")
        return 1
    能力, 行 = 评估能力(), []
    能 = {x["小时"]: x["可削减功率"] for x in 能力["逐时"]}
    for 名, 应 in 邀约题.items():
        r = 需求响应agent.读邀约((题目 / f"{名}.txt").read_text(encoding="utf-8"))
        得 = {k: r["字段"][k]["值"] for k in 应}
        行.append(("邀约", 名[2:], 得 == 应, 应, 得, r["提示"]))
    r = 需求响应agent.读邀约("各部门注意，明天上午9点在二楼会议室开安全生产会，请准时参加。")
    行.append(("邀约", "会议通知", not r["是邀约"], "不是邀约", "不是邀约" if not r["是邀约"] else "当成了邀约", r["提示"]))
    for 话, 应, 问 in 现场题:
        r = 负荷agent.读说明(话, 能力)
        得 = r["最大削减"]
        if 问:
            对 = r["大模型成功"] and r["需要人工填"]
        else:
            值 = {t: 能[t] / 2 if v == 半 else v for t, v in 应.items()}
            对 = r["大模型成功"] and not r["需要人工填"] and 得.keys() == 值.keys() and all(abs(得[t] - 值[t]) < 0.01 for t in 值)
        行.append(("现场说明", 话, 对, "应追问" if 问 else 应, 得, "；".join(r["需要追问"]) or r["提示"]))
    甲 = 计算方案()
    案 = dict(状态="结束：已完成核算", 时刻="2026-09-25 08:45", 记录=[], 限制={"最大削减": {}, "说明": ""}, 邀约=甲["邀约"], 初步方案=甲, 方案=甲, 说明={"文字": ""}, 现场说明="", 决定={"决定": "参与"}, 等待="", 结果=dict(执行=甲["执行"]))
    # 能源助手：(原话, 回答里应出现的内容, 应转到哪里)
    for 题, 含, 转 in [("执行后响应收益是多少？", f"{甲['执行']['响应收益']:.1f}", ""), ("9月22日买了多少电？", f"{不参与('2026-09-22', True)[1]['购电量']:.1f}", ""), ("预计响应收益由哪两部分组成？", f"{甲['日前']['预计费用节约']:.1f}", ""), ("执行后减排多少？", f"{甲['执行']['减排']:.1f}", ""),
                    ("9月24日光伏日前预测什么时候降得最快？", 爬坡(当天数据("2026-09-24")["光伏短期"])[1]["到"].split("—")[0], ""), ("福建需求响应的补贴金额怎么计算？", "", "政策"), ("帮我直接批准这次申报", "", "工作台"), ("明天厦门会下雨吗？", "查不到", "")]:
        r = 能源助手.回答(题, 案, "", 案["时刻"])
        行.append(("能源助手", 题, 含 in r["回答"].replace(" ", "") and r["转"] == 转 and not r["备注"], f"含“{含}”" if 含 else f"转到{转}", r["回答"], "、".join(r["工具"]) or r["备注"]))
    # 政策标准查询：(原话, 回答里应出现的内容, 应引用的文件；None表示应说明没有查到)
    for 题, 含, 文 in [("福建需求响应的补贴金额怎么计算？", "系数", "需求响应实施方案"), ("大工业用户的响应基线怎么算？", "5", "基线"), ("零碳园区清洁能源消费占比要求是多少？", "90%", "零碳园区"), ("个人所得税怎么申报？", "", None)]:
        r = 政策查询.回答(题)
        对 = r["备注"] == "没有答案" or not r["资料"] if 文 is None else r["来源"].startswith("大模型") and 含 in r["回答"] and any(文 in x["文件"] for x in r["资料"])
        行.append(("政策标准查询", 题, 对, f"含“{含}”，引用{文}" if 文 else "说明没有查到", r["回答"], r["备注"]))
    for 类, 题, 对, 应, 得, 注 in 行:
        print(f"{'对' if 对 else '错'}  {类}：{题}" + ("" if 对 else f"\n    应为{应}\n    得到{得}\n    {注}"))
    文件 = 运行目录 / f"试测_{datetime.now():%Y%m%d_%H%M%S}.csv"
    文件.parent.mkdir(parents=True, exist_ok=True)
    with 文件.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["类别", "题目", "是否正确", "应得", "得到", "提示", "模型名"])
        w.writerows((*x, 大模型.模型名) for x in 行)
    print(f"\n{大模型.模型名}：{len(行)}题对了{sum(x[2] for x in 行)}题。明细在 {文件}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
