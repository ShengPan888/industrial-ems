"""保存生成的文件。"""
from ...core.errors import 输入有误
from ...core.project.paths import 报告目录

存放 = 报告目录


def 存文档(文档, 名):
    """保存 Word，返回路径。"""
    存放.mkdir(parents=True, exist_ok=True)
    路 = 存放 / 名
    try:
        文档.save(str(路))
    except PermissionError:
        raise 输入有误(f"“{名}”正在Word里打开，请先关掉再下载") from None
    return 路
