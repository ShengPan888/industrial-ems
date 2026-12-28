"""大语言模型接口：把一段文字交给DeepSeek，取回JSON。

调用失败就报“大模型失败”，由人来填写，不用程序结果冒充模型结果。
"""
import json
import time
from datetime import datetime

import httpx

from ...core.errors import 大模型失败
from ...evidence.call_log import 记录
from ..storage.secrets import 读密钥

地址 = "https://api.deepseek.com/chat/completions"
模型名 = "deepseek-flash"


def _发送(密钥, 正文):
    """真正联网的地方。测试流程时只替换这一个函数。"""
    r = httpx.post(地址, json=正文, headers={"Authorization": f"Bearer {密钥}"}, timeout=httpx.Timeout(60, connect=10))
    if r.status_code != 200:
        原因 = {401: "密钥不正确", 402: "账户余额不足", 429: "请求太频繁，稍后再试"}.get(r.status_code, "服务返回错误")
        raise 大模型失败(f"DeepSeek{原因}（{r.status_code}）")
    return r.json()


def 问(用途, 系统, 用户):
    """返回JSON对象。返回空白或不是JSON时重试一次。每次调用都记下日期、模型名、输入和输出。"""
    密钥 = 读密钥()
    if not 密钥:
        raise 大模型失败("还没有填写DeepSeek密钥")
    正文 = dict(model=模型名, messages=[dict(role="system", content=系统), dict(role="user", content=用户)],
              response_format={"type": "json_object"}, thinking={"type": "disabled"}, temperature=0, max_tokens=2000)
    for 次 in (1, 2):
        起, 回, 错 = time.time(), {}, ""
        try:
            回 = _发送(密钥, 正文)
            文 = 回["choices"][0]["message"]["content"] or ""
            值 = json.loads(文)
            if not isinstance(值, dict):
                raise ValueError
            return 值
        except 大模型失败 as e:
            错 = str(e)
            raise
        except httpx.HTTPError as e:
            错 = f"连不上DeepSeek（{type(e).__name__}）"
            if 次 == 1 and isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout)):      # 网络偶尔连不上，再试一次
                continue
            raise 大模型失败(错) from None
        except (ValueError, KeyError, IndexError, TypeError):
            错 = "返回的内容不是可用的JSON"
        finally:
            选 = (回.get("choices") or [{}])[0] if isinstance(回, dict) else {}
            记录(时间=datetime.now().isoformat(timespec="seconds"), 用途=用途, 第几次=次, 模型=回.get("model", 模型名),
                 用时秒=round(time.time() - 起, 2), 用量=回.get("usage"), 系统=系统, 用户=用户,
                 输出=(选.get("message") or {}).get("content"), 错误=错)
    raise 大模型失败(错)
