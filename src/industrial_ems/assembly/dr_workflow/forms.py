"""人工填写内容的检查：对了才往下走。"""
import json

from ...core.contracts import 邀约
from ...core.errors import 输入有误
from ...inference.agents import dr_agent as 需求响应agent
from ...validation.invitation import 检查邀约


def 转普通(x):
    """转成普通JSON内容再存，避免数据库里出现特殊类型。"""
    return json.loads(json.dumps(x, ensure_ascii=False))


def 建邀约(字段):
    """把字段表变成优化模型的输入。时间必须是整点。"""
    def 整点(k):
        try:
            h, m = str(字段[k]["值"]).split(":")
            h, m = int(h), int(m)
        except ValueError:
            raise 输入有误(f"{字段[k]['名称']}应写成14:00这样的格式") from None
        if m:
            raise 输入有误(f"{字段[k]['名称']}不是整点，目前的模型按小时计算，不能处理")
        return h
    y = 邀约(响应日=str(字段["响应日"]["值"]), 开始=整点("开始"), 结束=整点("结束"),
           功率上限=字段["功率上限"]["值"], 功率下限=字段["功率下限"]["值"], 补偿单价=字段["补偿单价"]["值"])
    检查邀约(y)
    return y


def _数(x, 名):
    if isinstance(x, bool) or x is None or x == "":
        raise 输入有误(f"请填写{名}")
    try:
        return float(x)
    except (TypeError, ValueError):
        raise 输入有误(f"{名}必须是数字") from None


def 检查填写(s, 步骤, 内容, 不可信=()):
    """不可信：运行监视里数据异常的动辅设备。它们要么不参与，要么由主管现场核实。"""
    人 = str(内容.get("人") or "").strip()[:20]
    if not 人:
        raise 输入有误("请填写处理人")
    if 步骤 == "核对邀约":
        if 内容.get("重读"):
            return dict(人=人, 重读=True)
        给, 表 = 内容.get("字段") or {}, 转普通(s["解析"]["字段"])
        新 = {}
        for k, 名 in 需求响应agent.必填.items():
            v = 给.get(k)
            if k in ("功率下限", "功率上限", "补偿单价"):
                新[k] = _数(v, 名)
            else:
                新[k] = str(v or "").strip()
                if not 新[k]:
                    raise 输入有误(f"请填写{名}")
            表[k]["值"] = 新[k]
        建邀约(表)
        return dict(人=人, 字段=新)
    if 步骤 == "写现场说明":
        说 = str(内容.get("说明") or "").strip()
        if len(说) > 1000:
            raise 输入有误("说明不能超过1000字")
        return dict(人=人, 说明=说)
    if 步骤 == "主管确认":
        if 内容.get("重写"):
            return dict(人=人, 重写=True)
        给, 上限 = 内容.get("最大削减") or {}, {}
        for x in s["初步方案"]["能力"]["逐时"]:
            t = str(x["小时"])
            if t not in 给:
                raise 输入有误(f"请确认{t}:00—{x['小时'] + 1}:00能否响应")
            上限[t] = None if 给[t] is None else _数(给[t], f"{t}:00—{x['小时'] + 1}:00最多能削减的功率")
            if 上限[t] is not None and not 0 <= 上限[t] < 1e6:
                raise 输入有误("最多能削减的功率不能为负，也不能过大")
            if 上限[t] is not None and 上限[t] >= round(x["可削减功率"], 2):    # 页面只显示两位小数，照着填等于不限制
                上限[t] = None
        名单, 停 = [x["名称"] for x in s["初步方案"]["能力"]["设备"]], {}
        for t, v in (内容.get("停用") or {}).items():
            if t not in 上限 or not isinstance(v, list) or not set(v) <= set(名单):
                raise 输入有误("设备限制填写有误")
            if v:
                停[t] = [n for n in 名单 if n in v]
        还用 = [n for n in 不可信 if any(上限[t] != 0 and n not in 停.get(t, []) for t in 上限)]
        if 还用 and not 内容.get("已核实"):
            raise 输入有误(f"{'、'.join(还用)}的监测数据异常。请让它不参与，或现场核实后勾选确认")
        return dict(人=人, 最大削减=上限, 停用=停, 核实=f"{'、'.join(还用)}监测数据异常，已现场核实" if 还用 else "")
    if 步骤 == "负责人决定":
        定 = 内容.get("决定")
        if 定 not in ("参与", "不参与", "退回"):
            raise 输入有误("请选择参与、不参与或退回")
        if 定 == "参与" and not s["方案"]["可以参与"]:
            raise 输入有误("当前方案达不到邀约下限，不能选择参与")
        if 定 == "退回" and not s["初步方案"]["可以参与"]:
            raise 输入有误("没有生产限制时也达不到邀约下限，退回没有意义")
        return dict(人=人, 决定=定, 意见=str(内容.get("意见") or "").strip()[:200])
    if 步骤 == "确认核算":
        return dict(人=人)
    raise 输入有误("未知步骤")
