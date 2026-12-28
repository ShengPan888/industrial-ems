"""遥信、遥测的数据质量。

读数、状态都是“每 15 min 一个”的序列，没收到的读数是 nan，没收到的状态是空字符串。
四个指标的口径是本项目自己定义的，换到实际系统时要按当地的考核办法修改：
    设备在线率    最近没有连续缺数的设备数 ÷ 设备总数
    数据完整率    收到的读数个数 ÷ 应收的读数个数
    遥测合格率    总表与分表之和相差不超过允许偏差的时刻数 ÷ 数据齐全的时刻数
    遥信正确率    运行状态与功率相符的次数 ÷ 收到的状态个数
"""
import numpy as np

停机上限, 运行下限 = 0.03, 0.01      # 占额定功率的比例。停机时功率不应超过前者，运行时不应低于后者
越限倍数 = 1.2
停机态 = ("停止", "待机")


def 诊断(读数, 状态, 额定):
    """看最近的信号，判断一台设备现在能不能信。返回 (结论, 说明)，结论为正常、中断、越限或状态不符。"""
    if not len(读数):
        return "正常", ""
    if np.isnan(读数[-2:]).all():
        缺 = 0
        while 缺 < len(读数) and np.isnan(读数[-1 - 缺]):
            缺 += 1
        return "中断", f"已有{缺 * 15}分钟没有收到数据"
    v = 读数[~np.isnan(读数)][-1]
    if abs(v) > 越限倍数 * 额定:
        return "越限", f"读数{v:.0f} kW，超过额定功率{额定:.0f} kW"
    态 = next((s for s in reversed(状态) if s), "")
    if 态 in 停机态 and abs(v) > 0.1 * 额定:
        return "状态不符", f"状态为{态}，但功率有{v:.0f} kW"
    return "正常", ""


def 质量指标(全部, 总表, 分表, 允许偏差):
    """全部：{设备: dict(读数, 状态, 额定, 结论)}。总表：由并网点、光伏、储能读数算出的园区负荷；分表：各分表读数。没有数据时返回 None。"""
    读 = np.array([x["读数"] for x in 全部.values()])
    if not 读.size:
        return None
    分, 总 = np.array(分表).sum(axis=0), np.asarray(总表)
    齐 = ~np.isnan(分) & ~np.isnan(总)
    对 = 收 = 0
    for x in 全部.values():
        for v, s in zip(x["读数"], x["状态"]):
            if s and not np.isnan(v):
                收 += 1
                对 += abs(v) <= 停机上限 * x["额定"] if s in 停机态 else s == "合闸" or abs(v) >= 运行下限 * x["额定"]
    return dict(在线=sum(x["结论"] != "中断" for x in 全部.values()), 设备数=len(全部), 应收=int(读.size), 收到=int((~np.isnan(读)).sum()),
                在线率=sum(x["结论"] != "中断" for x in 全部.values()) / len(全部), 完整率=float((~np.isnan(读)).mean()),
                合格率=float((np.abs(总 - 分)[齐] <= 允许偏差 * np.abs(总[齐])).mean()) if 齐.any() else None, 遥信正确率=float(对 / 收) if 收 else None)


def 负荷感知(分表, 总表, 坏):
    """各部分现在用多少电。只有一块分表不可信时，用总表减其余分表推算它；两块以上就推不出来，返回 None。"""
    出 = {k: (float(v[-1]) if k not in 坏 and not np.isnan(v[-1]) else None) for k, v in 分表.items()}
    缺 = [k for k, v in 出.items() if v is None]
    推 = ""
    if len(缺) == 1 and not np.isnan(总表[-1]):
        推 = 缺[0]
        出[推] = max(float(总表[-1]) - sum(v for k, v in 出.items() if k != 推), 0.0)
    return 出, 推
