"""运行监视：信号诊断、数据质量指标、自平衡，以及数据异常时需求响应要求人工核实。"""
import numpy as np
import pytest

from industrial_ems.assembly.dr_workflow.service import 流程
from industrial_ems.assembly.platform.timeline import 画面
from industrial_ems.core.errors import 输入有误
from industrial_ems.core.project.settings import 监视
from industrial_ems.domains.monitoring import 自平衡, 诊断, 质量指标, 负荷感知
from industrial_ems.integration.project import 数据

空 = np.nan
填 = dict(响应日="2026-09-24", 开始="14:00", 结束="16:00", 功率下限=100, 功率上限=200, 补偿单价=4)


def test_diagnosis_rules():
    运 = ["运行"] * 3
    assert 诊断(np.array([100.0, 空, 101]), 运, 200)[0] == "正常"                 # 偶尔缺一个点不报警
    assert 诊断(np.array([100.0, 空, 空]), ["运行", "", ""], 200) == ("中断", "已有30分钟没有收到数据")
    assert 诊断(np.array([100.0, 100, 500]), 运, 200)[0] == "越限"
    assert 诊断(np.array([100.0, 100, 100]), ["停止"] * 3, 200)[0] == "状态不符"


def test_quality_by_hand():
    """两块表、四个时刻的小例子，数字可以心算。"""
    甲 = dict(读数=np.array([100.0, 100, 空, 100]), 状态=["运行", "停止", "", "运行"], 额定=200, 结论="正常")
    乙 = dict(读数=np.array([50.0, 50, 50, 80]), 状态=["运行"] * 4, 额定=200, 结论="正常")
    q = 质量指标({"甲": 甲, "乙": 乙}, np.array([150.0, 150, 150, 150]), [甲["读数"], 乙["读数"]], 0.02)
    assert (q["收到"], q["应收"], q["在线率"]) == (7, 8, 1.0)
    assert q["合格率"] == pytest.approx(2 / 3) and q["遥信正确率"] == pytest.approx(6 / 7)


def test_missing_meter_is_estimated_only_when_possible():
    表 = {"a": np.array([10.0]), "b": np.array([空]), "c": np.array([30.0])}
    assert 负荷感知(表, np.array([60.0]), {"b"}) == ({"a": 10.0, "b": 20.0, "c": 30.0}, "b")
    出, 推 = 负荷感知(表, np.array([60.0]), {"a", "b"})
    assert 出["a"] is None and 出["b"] is None and 推 == ""


def test_self_balance_by_hand():
    assert 自平衡(100.0, 20.0, 200.0, 120.0) == dict(光伏自用比例=0.8, 用电自给比例=0.4)
    assert 自平衡(0.0, 0.0, 200.0, 200.0)["光伏自用比例"] is None


def test_parts_sum_to_total_load():
    D = 数据()
    assert np.abs(D.分项15.sum(axis=1) - D.负荷15).max() < 0.005 and D.分项15.min().min() >= 0
    分表 = {k + "电表" for k in D.分项15.columns}
    assert 分表 < {k for l in 监视["网关"].values() for k in l} == set(监视["额定功率_kW"])


@pytest.mark.parametrize("情景, 异常, 不可信", [("正常", [], []), ("空压站电表掉线", ["中断"], ["空压站"]), ("动力站房网关离线", ["中断"] * 4, ["制冷站", "空压站", "水泵", "照明及其他"]),
                                       ("制冷站读数跳变", ["越限"], ["制冷站"]), ("水泵运行信号错误", ["状态不符"], ["水泵"])])
def test_scenarios(tmp_path, 情景, 异常, 不可信):
    流 = 流程(tmp_path / "a.db")
    流.设情景("", 情景)
    p = 画面(None, 库=流.库, 情景=流.情景(""))
    m = p["监视"]
    assert [x["结论"] for x in m["异常"]] == 异常 and m["不可信设备"] == 不可信
    assert m["点数"] == 40 == len(m["分项曲线"]["空压站"])                          # 只有 10:00 以前的数据
    assert m["质量"]["在线"] == 10 - 异常.count("中断")
    if 情景 != "动力站房网关离线":
        assert sum(m["感知"].values()) == pytest.approx(p["今日"]["当前负荷"], rel=0.02)      # 推算的部分也算在内


def test_untrusted_device_needs_confirmation(tmp_path):
    """数据异常的设备，要么不参与，要么主管核实，否则不能编制方案。"""
    流 = 流程(tmp_path / "a.db")
    流.设情景("", "空压站电表掉线")
    编 = 流.新建("日前需求响应邀约")["编号"]                                    # 没有密钥，全部人工填写
    流.处理(编, "核对邀约", dict(人="负责人", 字段=填))
    流.推进(编, "2026-09-23 18:00")
    流.处理(编, "写现场说明", dict(人="主管", 说明=""))
    确 = dict(人="主管", 最大削减={"14": None, "15": None})
    with pytest.raises(输入有误, match="空压站"):
        流.处理(编, "主管确认", 确)
    c = 流.处理(编, "主管确认", dict(确, 停用={"14": ["空压站"], "15": ["空压站"]}))
    assert not c["方案"]["可以参与"]                                          # 去掉空压站后达不到 100 kW 下限
    流.处理(编, "负责人决定", dict(人="负责人", 决定="退回"))
    流.处理(编, "写现场说明", dict(人="主管", 说明=""))
    c = 流.处理(编, "主管确认", dict(确, 已核实=True))
    assert c["方案"]["可以参与"] and any("已现场核实" in x["事"] for x in c["记录"])
