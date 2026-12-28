"""核对平台算出的结果和回归基准是否一致，并检查邀约、现场限制的处理。
运行：python -m tests.acceptance.check_reference_numbers"""
import sys

import numpy as np

from industrial_ems.core.contracts import 现场限制, 邀约
from industrial_ems.core.errors import 输入有误
from industrial_ems.inference.dispatch import 计算方案
from industrial_ems.inference.forecasting import 四种预测, 数据, 日内滚动预测

from . import reference

结果表 = []


def 对事(名, 成立):
    结果表.append((名, "是" if 成立 else "否", "是", bool(成立)))


def 应报错(名, 做):
    try:
        做()
    except 输入有误:
        return 对事(名, True)
    对事(名, False)


def main():
    结果表.clear()
    for k, v in reference.写成(reference.计算()).items():
        结果表.append((k, v, reference.基准.get(k, "无"), v == reference.基准.get(k)))
    r = 计算方案()
    p, x = r["日前"], r["执行"]
    对事("方案的四项检查全部通过", set(r["检查"].values()) == {"通过"})

    # 现场预测和仓库里预先算好的预测逐日比较（测试集55天）
    D, 差 = 数据(), {}
    for 日 in sorted(set(D.负荷15.index.strftime("%Y-%m-%d"))):
        存 = D.取日(日)
        for k, v in 四种预测(日).items():
            同 = v.shape == 存[k].shape and (np.isnan(v) == np.isnan(存[k])).all()
            差[k] = max(差.get(k, 0), np.nanmax(np.abs(v - 存[k])) if 同 else np.inf)
    for k, v in 差.items():
        对事(f"{k}现场预测与算例数据一致（55天最大差{v:.4f} kW）", v < 0.02)

    # 邀约和现场限制的处理
    甲 = 计算方案(限制=现场限制({15: 0}, "15点以后空调不能停"))
    对事("15点后不能削减：只在14—15时参与", list(甲["日前"]["协议响应量"]) == [14])
    乙 = 计算方案(限制=现场限制({14: 500}), 做日内=False)
    对事("现场限制只能收紧，不能放大", 乙["日前"]["协议响应量"][14] == p["协议响应量"][14])
    丙 = 计算方案(邀约(功率下限=199.0))
    对事("达不到邀约下限：给出不参与", not 丙["可以参与"] and "日前" not in 丙)
    丁 = 计算方案(邀约(补偿单价=2.0), 做日内=False)
    对事("单价减半，补偿减半", abs(丁["日前"]["预计响应补偿"] * 2 - p["预计响应补偿"]) < 1e-6)
    应报错("开始晚于结束会被拦下", lambda: 计算方案(邀约(开始=16, 结束=14)))
    应报错("限制写在响应时段外会被拦下", lambda: 计算方案(限制=现场限制({18: 0})))
    应报错("单价为负会被拦下", lambda: 计算方案(邀约(补偿单价=-1.0)))
    应报错("换成别的日期会被拦下", lambda: 计算方案(邀约(响应日="2026-09-25")))
    对事("再算一次默认算例，结果不变", 计算方案()["执行"]["响应收益"] == x["响应收益"])
    对事("23:45起报只有1步预测", len(日内滚动预测(95)["光伏"]) == 1)

    for 名, 算得, 参考, 过 in 结果表:
        print(("通过  " if 过 else "不符  ") + f"{名}：平台 {算得}，应为 {参考}")
    坏 = sum(not t[3] for t in 结果表)
    print(f"\n共{len(结果表)}项，" + ("全部通过。" if not 坏 else f"{坏}项不符，请先查清原因。"))
    return 1 if 坏 else 0


if __name__ == "__main__":
    sys.exit(main())
