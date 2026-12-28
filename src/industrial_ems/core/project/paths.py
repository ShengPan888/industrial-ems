"""运行时文件放在哪里。

默认：在仓库里运行时用仓库根目录下的 runtime/，装成普通包时用当前目录下的 runtime/。
可以用环境变量 INDUSTRIAL_EMS_HOME 指定别的位置。
"""
import os
from pathlib import Path


def _找运行目录():
    if 指定 := os.environ.get("INDUSTRIAL_EMS_HOME", "").strip():
        return Path(指定).expanduser().resolve()
    仓库 = Path(__file__).resolve().parents[4]
    return (仓库 if (仓库 / "pyproject.toml").exists() else Path.cwd()) / "runtime"


运行目录 = _找运行目录()
库文件 = 运行目录 / "platform.db"               # 流程进度和 8 张业务表
调用记录文件 = 运行目录 / "llm_calls.jsonl"      # 每次大模型调用的输入输出
报告目录 = 运行目录 / "reports"                  # 下载过的 Word
用户知识目录 = 运行目录 / "knowledge"             # 用户自己导入的政策、标准
密钥文件 = Path.home() / ".industrial_ems" / "deepseek.key"   # 在用户目录，不在仓库里
