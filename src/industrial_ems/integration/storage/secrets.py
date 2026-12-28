"""密钥：环境变量 DEEPSEEK_API_KEY 优先，其次是用户目录下的 .industrial_ems/deepseek.key。不写入仓库和任何记录。"""
import os

from ...core.project.paths import 密钥文件


def 读密钥():
    k = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    return k or (密钥文件.read_text(encoding="utf-8").strip() if 密钥文件.exists() else "")


def 存密钥(k):
    k = k.strip()
    if not k or not k.isascii() or any(c.isspace() for c in k):
        raise ValueError("密钥不对：不能为空，不能有空格或中文")
    密钥文件.parent.mkdir(parents=True, exist_ok=True)
    密钥文件.write_text(k, encoding="utf-8")
    try:
        密钥文件.chmod(0o600)
    except OSError:
        pass
