"""启动网页服务。只在本机打开，别的电脑访问不到。"""
import socket
import threading
import webbrowser

import uvicorn

from ...core.project.settings import 园区名
from .api import 建应用


def _找端口():
    for p in range(8765, 8785):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)):
                return p
    raise RuntimeError("8765—8784端口都被占用")


def 启动(端口=None, 打开浏览器=True):
    口 = 端口 or _找端口()
    网址 = f"http://127.0.0.1:{口}"
    print(f"{园区名}微电网能量管理平台：{网址}\n使用时不要关闭这个窗口。用完直接关掉窗口，进度会保留。", flush=True)
    if 打开浏览器:
        threading.Timer(2, webbrowser.open, (网址,)).start()
    uvicorn.run(建应用(), host="127.0.0.1", port=口, log_level="warning")
