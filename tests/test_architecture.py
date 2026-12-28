"""检查分层：每一层只能引用它下面的层。改代码时如果引用反了，这里会报出是哪个文件。"""
import ast
from pathlib import Path

import industrial_ems
from industrial_ems.core import ports
from industrial_ems.integration import solver
from industrial_ems.integration.llm import deepseek
from industrial_ems.integration.models import load, pv
from industrial_ems.integration.rag import retriever

包 = Path(industrial_ems.__file__).parent
可引用 = {
    "core": set(),
    "domains": {"core"},
    "validation": {"core", "domains"},
    "evidence": {"core", "domains"},
    "integration": {"core", "domains", "evidence"},
    "inference": {"core", "domains", "validation", "evidence", "integration"},
    "reporting": {"core", "integration"},
    "assembly": {"core", "domains", "validation", "evidence", "integration", "inference", "reporting"},
}


def _引用(文件):
    """文件里引用到的模块，写成从包开始的完整名字。"""
    位 = ("industrial_ems", *文件.relative_to(包).with_suffix("").parts)
    for n in ast.walk(ast.parse(文件.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            yield from (a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            头 = 位[:-n.level] if n.level else ()
            yield from (".".join([*头, *([n.module] if n.module else []), a.name]) for a in n.names)


def test_layers():
    错 = []
    for 层, 许 in 可引用.items():
        for f in (包 / 层).rglob("*.py"):
            for m in _引用(f):
                段 = m.split(".")
                if 段[0] == "industrial_ems" and 段[1] in 可引用 and 段[1] not in 许 | {层}:
                    错.append(f"{f.relative_to(包)} 引用了 {m}")
    assert not 错, "\n".join(错)


def test_only_solver_uses_gurobi():
    用 = {f.relative_to(包).parts[:2] for f in 包.rglob("*.py") if any(m.split(".")[0] == "gurobipy" for m in _引用(f))}
    assert 用 == {("integration", "solver")}


def test_adapters_satisfy_ports():
    assert isinstance(pv, ports.预测模型) and isinstance(load, ports.预测模型)
    assert isinstance(solver, ports.调度求解器)
    assert isinstance(deepseek, ports.语言模型)
    assert isinstance(retriever, ports.检索器)
