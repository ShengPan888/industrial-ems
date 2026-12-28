"""用户知识库：导入、列出、删除自己合法取得的政策和标准文件。

支持 txt、md、pdf（pdf 需要 pip install "industrial-ems[pdf]"）。内容只存在本机 runtime/knowledge/，不进入仓库。
"""
import hashlib
import json
import re
from pathlib import Path

from ...core.errors import 输入有误
from ...core.project.paths import 用户知识目录

单段上限 = 400


def _读文件(路):
    """返回 [(页码或None, 文字)]。"""
    后缀 = 路.suffix.lower()
    if 后缀 in (".txt", ".md"):
        for 码 in ("utf-8-sig", "gb18030"):
            try:
                return [(None, 路.read_text(encoding=码))]
            except UnicodeDecodeError:
                continue
        raise 输入有误("读不出文字编码，请另存为 UTF-8")
    if 后缀 == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise 输入有误('导入 pdf 需要先安装：pip install "industrial-ems[pdf]"') from None
        return [(i + 1, p.extract_text() or "") for i, p in enumerate(PdfReader(str(路)).pages)]
    raise 输入有误("只支持 txt、md、pdf 文件")


def 切片(文字):
    """按段落切分，太短的合并，太长的按句子断开。"""
    段, 出, 攒 = [x.strip() for x in re.split(r"\n\s*\n|\r\n\s*\r\n", 文字) if x.strip()], [], ""
    for p in 段:
        for 句 in ([p] if len(p) <= 单段上限 else re.findall(r"[^。；\n]+[。；\n]?", p)):
            for k in range(0, len(句), 单段上限):
                块 = 句[k:k + 单段上限]
                if 攒 and len(攒) + len(块) > 单段上限:
                    出.append(攒.strip())
                    攒 = ""
                攒 += 块 + ("\n" if 句 is p else "")
    return 出 + ([攒.strip()] if 攒.strip() else [])


def 导入(文件, 标题=None):
    """导入一份文件，同名的会被替换。返回片段数。"""
    路 = Path(文件)
    if not 路.is_file():
        raise 输入有误(f"找不到文件：{文件}")
    名 = (标题 or 路.stem).strip()
    号 = "U" + hashlib.sha256(名.encode()).hexdigest()[:8]
    片 = [dict(编号=f"{号}-{n + 1:04d}", 文件=名, 页=页, 章节=None, 类别="user", 内容=块, 同文=[])
         for n, (页, 块) in enumerate((页, 块) for 页, 文 in _读文件(路) for 块 in 切片(文))]
    if not 片:
        raise 输入有误("文件里没有读到文字。扫描件需要先做文字识别")
    用户知识目录.mkdir(parents=True, exist_ok=True)
    (用户知识目录 / f"{号}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in 片), encoding="utf-8")
    return len(片)


def 用户片段():
    return [json.loads(x) for f in sorted(用户知识目录.glob("U*.jsonl")) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]


def 删除(标题):
    文件 = 用户知识目录 / f"U{hashlib.sha256(标题.strip().encode()).hexdigest()[:8]}.jsonl"
    if not 文件.exists():
        raise 输入有误(f"用户知识库里没有“{标题}”。内置文件不能删除")
    文件.unlink()
