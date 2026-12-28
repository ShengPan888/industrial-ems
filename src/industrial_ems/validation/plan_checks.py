"""优化方案的独立检查：功率平衡、储能电量、日末电量、不同时充放电。"""
import numpy as np


def 检查方案(d, 计划, 运行, P, 设备=()):
    """对算出的方案再独立查一遍，不通过就不给出结果。"""
    r = 运行
    平衡 = np.abs(d["光伏"] + r["购"] + r["dis"] - d["负荷"] + r["DR"] - r["补"] - r["ch"] - r["售"]).max()
    平衡 = max(平衡, np.abs(d["光伏短期"] + 计划["b"] + 计划["dis"] - d["负荷短期"] + 计划["r"] - 计划["a"] - 计划["ch"] - 计划["s"]).max())
    电量 = np.concatenate([计划["E"], r["E"]])
    项 = {"功率平衡": 平衡 < 0.01,
         "储能电量在允许范围内": 电量.min() > P["E下"] - 1e-3 and 电量.max() < P["E上"] + 1e-3,
         "日末电量回到日初": abs(计划["E"][-1] - P["E0"]) < 1e-3 and abs(r["E"][-1] - P["E0"]) < 1e-3,
         "不同时充放电": max(np.minimum(r["ch"], r["dis"]).max(), np.minimum(计划["ch"], 计划["dis"]).max()) < 1e-4}
    量 = {x["名称"]: x for x in 计划["设备"]}
    项["动辅设备不超能力"] = all(np.all(np.array(量[x["名称"]][k]) <= np.array(x[上]) + 1e-4) for x in 设备 for k, 上 in (("削减", "上限"), ("补用电", "补上限")))
    项["补用电量足够"] = all(abs(sum(量[x["名称"]]["补用电"]) - x["补用电系数"] * sum(量[x["名称"]]["削减"])) < 1e-3 for x in 设备)
    坏 = [k for k, v in 项.items() if not v]
    if 坏:
        raise RuntimeError("方案未通过检查：" + "、".join(坏))
    return {k: "通过" for k in 项}
