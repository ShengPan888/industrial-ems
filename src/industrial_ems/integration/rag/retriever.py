"""知识库检索（BM25）。语料是内置的政府公开文件，加上用户自己导入的文件。
只负责找资料，不回答问题。文件是否现行有效没有核实，引用时要说明。"""
import json
import logging
import math
import re
import tempfile
import unicodedata
import warnings
from collections import Counter
from functools import lru_cache
from pathlib import Path

with warnings.catch_warnings():
    warnings.simplefilter("ignore", SyntaxWarning)    # jieba 自身的转义写法在新版 Python 下会报警告
    import jieba

from .importer import 用户片段

目录 = Path(__file__).resolve().parent / "knowledge"


class _库:
    def __init__(self):
        self.片段 = [json.loads(x) for x in (目录 / "chunks.jsonl").read_text(encoding="utf-8").splitlines()] + 用户片段()
        self.表 = json.loads((目录 / "lexicon.json").read_text(encoding="utf-8"))
        self.停 = set(self.表["停用"])
        jieba.setLogLevel(logging.WARNING)
        self.分词器 = jieba.Tokenizer()
        self.分词器.tmp_dir, self.分词器.cache_file = tempfile.gettempdir(), "industrial_ems_jieba.cache"
        self.分词器.initialize()
        for w in self.表["词"]:
            self.分词器.add_word(w, freq=10 ** 6)
        词频 = [Counter(self.分词("\n".join(x for x in (c["文件"], c["章节"], c["内容"]) if x))) for c in self.片段]
        self.词频, self.长 = 词频, [sum(x.values()) for x in 词频]
        self.均长, n = sum(self.长) / len(self.长), len(词频)
        含 = Counter(w for x in 词频 for w in x)
        idf = {w: math.log(n - k + 0.5) - math.log(k + 0.5) for w, k in 含.items()}
        底 = self.表["epsilon"] * sum(idf.values()) / len(idf)
        self.idf = {w: v if v >= 0 else 底 for w, v in idf.items()}

    def 分词(self, s):
        出 = []
        for w in self.分词器.cut(unicodedata.normalize("NFKC", s).lower(), HMM=False):
            w = w.strip()
            if w and w not in self.停 and re.search(r"[\u4e00-\u9fffa-z0-9]", w):
                出 += [w, *self.表["拆分"].get(w, [])]
        return 出

    def 找(self, 问, 数):
        k1, b, 词 = self.表["k1"], self.表["b"], list(dict.fromkeys(self.分词(问)))
        词 += [y for w in 词 for y in self.表["同义"].get(w, []) if y not in 词]
        分 = []
        for i, f in enumerate(self.词频):
            s = sum(self.idf[w] * f[w] * (k1 + 1) / (f[w] + k1 * (1 - b + b * self.长[i] / self.均长)) for w in 词 if w in f)
            if s > 0:
                分.append((-s, self.片段[i]["编号"], i))
        出, 见 = [], set()
        for s, 号, i in sorted(分):
            c = self.片段[i]
            if 号 in 见:
                continue
            见 |= {号, *c["同文"]}                          # 两份文件里相同的内容只留一份
            出.append(dict(编号=号, 文件=c["文件"], 页=c["页"], 章节=c["章节"], 内容=c["内容"], 得分=round(-s, 3)))
            if len(出) == 数:
                break
        return 出


@lru_cache(maxsize=1)
def 库():
    return _库()


def 检索(问, 数=5):
    return 库().找(问, 数) if 问.strip() else []
