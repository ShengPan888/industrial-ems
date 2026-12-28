"""README 和文档里的数字要和实际结果一致，链接要能打开。"""
import json
import re
from pathlib import Path

import industrial_ems
from tests.acceptance.reference import 基准

根 = Path(__file__).resolve().parents[1]
读 = lambda f: (根 / f).read_text(encoding="utf-8")


def test_readme_case_numbers():
    文 = 读("README.md")
    for k in ("可削减14", "可削减15", "预计收益", "执行收益", "执行减排", "限制_预计收益", "限制_执行收益", "限制_执行减排", "费用_不参与", "费用_参与"):
        assert 基准[k] in 文, f"README 里没有{k}的当前值 {基准[k]}"


def test_model_metrics_in_docs():
    m, 自述, 文档 = json.loads(读("training/metrics.json")), 读("README.md"), 读("docs/models.md")
    for k in ("光伏日前", "负荷日前"):
        assert str(m[k]["模型"]["RMSE_kW"]) in 自述 and str(m[k]["模型"]["MAE_kW"]) in 文档
    for k in ("光伏日内", "负荷日内"):
        assert str(m[k]["16 步合计"]["模型"]["RMSE_kW"]) in 自述
        assert all(str(v["模型"]["RMSE_kW"]) in 文档 for v in m[k].values())


def test_experiment_numbers_in_docs():
    文 = 读("docs/experiments.md")
    for l in 读("experiments/results/summary.csv").lstrip("\ufeff").splitlines()[1:]:
        c = l.split(",")
        if c[2] == "全部":
            assert f"| {c[1]} | {c[3]} | {c[4]} | {c[5]} | {c[6]} |" in 文, l


def test_local_links_exist():
    for f in [*根.glob("*.md"), *(根 / "docs").glob("*.md"), *(根 / "training").glob("*.md"), *(根 / "experiments").glob("*.md")]:
        for l in re.findall(r"\]\(([^)#\s]+)[^)]*\)", f.read_text(encoding="utf-8")):
            assert l.startswith("http") or (f.parent / l).exists(), f"{f.name} 的链接打不开：{l}"


def test_versions_agree():
    assert f"version: {industrial_ems.__version__}\n" in 读("CITATION.cff") and industrial_ems.__version__ in 读("CHANGELOG.md")
