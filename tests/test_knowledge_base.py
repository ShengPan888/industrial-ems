"""知识库：内置文件的出处、检索、导入自己的文件。不连接大模型。"""
import json

import pytest

from industrial_ems.assembly.bootstrap import main
from industrial_ems.assembly.energy_assistant import policy
from industrial_ems.core.errors import 输入有误
from industrial_ems.integration.rag import importer, retriever

目录 = json.loads((retriever.目录 / "sources.json").read_text(encoding="utf-8"))


@pytest.fixture
def 空库(tmp_path, monkeypatch):
    monkeypatch.setattr(importer, "用户知识目录", tmp_path / "kb")
    retriever.库.cache_clear()
    yield tmp_path
    retriever.库.cache_clear()


def test_every_document_has_source(空库):
    数 = {}
    for c in retriever.库().片段:
        数[c["文件"]] = 数.get(c["文件"], 0) + 1
    assert 数 == {k: v["片段数"] for k, v in 目录["收录文件"].items()}
    assert all(v["发文机关"] and v["文号"] and v["链接"].startswith("http") for v in 目录["收录文件"].values())


def test_standards_are_listed_but_not_included(空库):
    名 = {c["文件"] for c in retriever.库().片段}
    assert len(目录["仅列目录的标准"]) == 2 and not 名 & {x["名称"] for x in 目录["仅列目录的标准"]}


def test_retrieval_returns_page_and_title(空库):
    r = retriever.检索("需求响应的补贴金额怎么算")
    assert r and any("补贴金额" in x["内容"] and x["页"] for x in r) and retriever.检索("  ") == []


def test_import_list_remove(空库, capsys):
    文 = 空库 / "测试规程.txt"
    文.write_text("第一条 示例园区压缩空气站巡检周期为九十七小时。\n\n第二条 巡检记录保存两年。", encoding="utf-8")
    assert main(["kb", "import", str(文), "--title", "压缩空气站巡检规程"]) == 0
    retriever.库.cache_clear()
    assert retriever.检索("压缩空气站巡检周期")[0]["文件"] == "压缩空气站巡检规程"
    assert "压缩空气站巡检规程" in str(policy.文件清单())
    assert main(["kb", "remove", "压缩空气站巡检规程"]) == 0
    retriever.库.cache_clear()
    assert "压缩空气站巡检规程" not in str(policy.文件清单())
    with pytest.raises(输入有误):
        importer.删除("不存在的文件")


def test_import_pdf(空库):
    pytest.importorskip("pypdf")
    fpdf = pytest.importorskip("fpdf")
    d = fpdf.FPDF()
    for t in ("Page one: valve A7 is inspected weekly.", "Page two: pump B3 is inspected monthly."):
        d.add_page()
        d.set_font("Helvetica", size=12)
        d.multi_cell(0, 8, t)
    d.output(str(空库 / "m.pdf"))
    assert importer.导入(空库 / "m.pdf", "Manual") == 2
    assert [x["页"] for x in importer.用户片段()] == [1, 2]


def test_refuses_without_evidence(空库, monkeypatch):
    """大模型说没有答案，或者没列依据、数字对不上，都不能当成回答。"""
    monkeypatch.setattr(policy, "问", lambda *a: {"能回答": False, "回答": "没有查到。", "资料": []})
    assert policy.回答("个人所得税怎么申报？")["备注"] == "没有答案"
    monkeypatch.setattr(policy, "问", lambda *a: {"能回答": True, "回答": "补贴为98765元。", "资料": ["Z1"]})
    assert policy.回答("需求响应的补贴金额怎么算")["来源"] == "程序"
