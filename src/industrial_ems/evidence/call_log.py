"""大模型调用记录：每次的时间、模型、用量、输入和输出。不记录密钥。"""
import json

from ..core.project.paths import 调用记录文件

记录文件 = 调用记录文件


def 记录(**内容):
    记录文件.parent.mkdir(parents=True, exist_ok=True)
    with 记录文件.open("a", encoding="utf-8") as f:
        f.write(json.dumps(内容, ensure_ascii=False) + "\n")


def 调用情况():
    """给“设置”窗口看的：一共调用过几次、最近一次是什么时候、用的哪个模型。只读记录文件。"""
    if not 记录文件.exists():
        return dict(次数=0, 失败=0, 最近=None)
    行 = [json.loads(x) for x in 记录文件.read_text(encoding="utf-8").splitlines() if x.strip()]
    成 = [x for x in 行 if not x["错误"]]
    取 = lambda x: dict(时间=x["时间"].replace("T", " "), 用途=x["用途"], 模型=x["模型"], 用时秒=x["用时秒"], 用量=(x.get("用量") or {}).get("total_tokens"))
    return dict(次数=len(成), 失败=len(行) - len(成), 最近=[取(x) for x in 成[-5:][::-1]])
