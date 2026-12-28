"""指纹：判断数据、模型或流程内容有没有变过。"""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from .. import __version__

包 = Path(__file__).resolve().parent.parent
范围 = ("integration/models", "integration/datasource", "integration/solver", "domains/dispatch", "domains/load", "config")


def 内容指纹(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


@lru_cache(maxsize=1)
def 数据指纹():
    """预测模型、输入数据和调度模型全部文件的校验值。文件一换，指纹就变。"""
    h = hashlib.sha256(__version__.encode())
    for p in sorted(x for 目录 in 范围 for x in (包 / 目录).rglob("*") if x.is_file() and "__pycache__" not in x.parts):
        h.update(p.relative_to(包).as_posix().encode() + p.read_bytes())
    return h.hexdigest()[:16]
