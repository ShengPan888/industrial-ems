"""运行环境自检：Python、依赖、求解器、模型、数据、知识库、写入权限、大模型密钥。不联网。"""
import platform
import sys
from importlib.metadata import PackageNotFoundError, version

依赖 = ("numpy", "pandas", "gurobipy", "fastapi", "uvicorn", "httpx", "langgraph", "langgraph-checkpoint-sqlite", "python-docx", "jieba")


def _依赖():
    return "，".join(f"{x} {version(x)}" for x in 依赖)


def _求解器():
    from ..integration.solver.environment import 取环境
    from ..inference.dispatch import 计算方案
    取环境()
    r = 计算方案(做日内=False)
    return f"日前优化求解成功，用时 {r['日前']['耗时']:.2f} 秒"


def _模型():
    from ..integration.models import load, pv
    return "，".join(f"{名}日前{len(m.day_ahead('2026-09-24'))}点、日内{len(m.intraday('2026-09-24 14:00'))}步" for 名, m in (("光伏", pv), ("负荷", load)))


def _数据():
    from ..integration.project import 数据
    return f"版本核对通过，全年用电 {数据().负荷1h.sum() / 1e6:.2f} GWh"


def _知识库():
    from .energy_assistant.policy import 文件清单
    x = 文件清单()
    return f"{sum(len(a['文件']) for a in x['类别'])} 份文件，{x['片段数']} 个片段"


def _写入():
    from ..core.project.paths import 运行目录
    运行目录.mkdir(parents=True, exist_ok=True)
    试 = 运行目录 / ".write_test"
    试.write_text("ok", encoding="utf-8")
    试.unlink()
    return str(运行目录)


def 自检():
    print(f"系统 {platform.platform()}，Python {platform.python_version()}")
    坏 = 0 if sys.version_info >= (3, 12) else 1
    if 坏:
        print("不通过  需要 Python 3.12 或以上")
    for 名, 做 in (("依赖", _依赖), ("算例数据", _数据), ("预测模型", _模型), ("求解器", _求解器), ("知识库", _知识库), ("运行目录可写", _写入)):
        try:
            print(f"通过    {名}：{做()}")
        except PackageNotFoundError as e:
            坏 += 1
            print(f"不通过  {名}：没有安装 {e.name}")
        except Exception as e:                       # 自检要把所有问题一次列出来
            坏 += 1
            print(f"不通过  {名}：{type(e).__name__}：{e}")
    from ..integration.storage.secrets import 读密钥
    print("提示    大模型密钥：" + ("已设置" if 读密钥() else "未设置。读邀约、读生产说明改为人工填写，能源助手不可用，政策查询只给原文；其余功能不受影响"))
    print("\n环境正常。" if not 坏 else f"\n有{坏}项不通过，常见问题见 docs/faq.md。")
    return 1 if 坏 else 0
