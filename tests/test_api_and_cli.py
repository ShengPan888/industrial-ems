"""网页接口和命令行能不能用。不连接大模型。"""
import pytest
from fastapi.testclient import TestClient

from industrial_ems.assembly.bootstrap import main
from industrial_ems.assembly.dr_workflow.service import 流程
from industrial_ems.assembly.platform.api import 建应用
from industrial_ems.evidence import call_log
from industrial_ems.integration.llm import deepseek

from tests.acceptance.reference import 基准


@pytest.fixture
def 端(tmp_path, monkeypatch):
    monkeypatch.setattr(deepseek, "读密钥", lambda: "")
    monkeypatch.setattr(call_log, "记录文件", tmp_path / "calls.jsonl")
    return TestClient(建应用(流程(tmp_path / "t.db"), 预热=False))


@pytest.mark.parametrize("路", ["/", "/static/app.js", "/static/style.css", "/static/echarts.min.js", "/static/park.png", "/api/state", "/api/samples",
                               "/api/board", "/api/assistant", "/api/policy", "/api/tables", "/api/calls", "/api/cases"])
def test_get(端, 路):
    assert 端.get(路).status_code == 200


def test_case_without_llm(端):
    """没有密钥时，邀约字段留空，由人填写。"""
    assert len(端.get("/api/samples").json()) == 3
    c = 端.post("/api/cases", json={"原文": 端.get("/api/samples").json()[0]["原文"]}).json()
    assert c["等待"] == "核对邀约" and c["解析"]["大模型成功"] is False
    r = 端.get(f"/api/cases/{c['编号']}/report/decision")
    assert r.status_code == 400 and "审批以后" in r.json()["错误"]
    assert 端.get(f"/api/cases/{c['编号']}/preview/unknown").status_code == 400


def test_cli_dispatch(capsys):
    assert main(["dispatch", "--limit", "15=0"]) == 0
    出 = capsys.readouterr().out
    assert 基准["限制_预计收益"] in 出 and 基准["限制_执行收益"] in 出


def test_cli_forecast(capsys):
    assert main(["forecast", "2026-09-24"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 26
    assert main(["forecast", "2020-01-01"]) == 2


def test_step_by_step_replay(tmp_path):
    """滚动优化、偏差分析各自按步显示：某一步的结果和平台时间走到那里时完全一样，没运行到的时段不给。"""
    from fastapi.testclient import TestClient

    from industrial_ems.assembly.dr_workflow.service import 流程
    from industrial_ems.assembly.platform.api import 建应用
    流 = 流程(tmp_path / "a.db")
    网, 编 = TestClient(建应用(流, 预热=False)), 流.新建("日前需求响应邀约")["编号"]
    流.处理(编, "核对邀约", dict(人="负责人", 字段=dict(响应日="2026-09-24", 开始="14:00", 结束="16:00", 功率下限=100, 功率上限=200, 补偿单价=4)))
    流.推进(编, "2026-09-23 18:00")
    流.处理(编, "写现场说明", dict(人="主管", 说明=""))
    流.处理(编, "主管确认", dict(人="主管", 最大削减={"14": None, "15": None}))
    流.处理(编, "负责人决定", dict(人="负责人", 决定="参与"))
    assert 网.get("/api/exec", params=dict(cid=编, q=0)).status_code == 400            # 9月24日还没开始
    流.推进(编, "2026-09-24 00:00")
    取 = lambda q: 网.get("/api/exec", params=dict(cid=编, q=q))
    空 = 取(0).json()
    assert 空["点数"] == 0 and all(not v for k, v in 空["曲线"].items() if k != "储能电量") and 取(1).status_code == 400
    流.推进(编, "2026-09-24 15:00")
    当时 = 网.get("/api/board", params=dict(cid=编)).json()["调度"]["执行"]
    流.推进(编, "2026-09-25 00:00")
    assert 取(60).json() == 当时 and 当时["响应"]["实际"]["响应补偿"] > 0
    assert 取(56).json()["响应"]["实际"]["响应补偿"] == 0                              # 14:00 还没有响应，不能提前算补偿
