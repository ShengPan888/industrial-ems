"""网页接口。只接受本机访问。"""
import threading
from pathlib import Path

from fastapi import Body, FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ...core.errors import 输入有误
from ...core.project.clock import 起点
from ...core.project.settings import 园区名
from ...evidence import call_log
from ...inference.dispatch import 不参与, 计算方案
from ...integration.llm import deepseek
from ...integration.storage import secrets
from .. import report_center
from ..dr_workflow.service import 流程
from ..energy_assistant import assistant as 能源助手, policy as 政策查询, tools as 工具
from .timeline import 执行回放, 画面


这里 = Path(__file__).resolve().parent
模型状态 = dict(状态="准备中", 说明="")


def _预热(流):
    """第一次计算要载入模型，约半分钟。启动时先算一遍，之后就快了。"""
    with 流.锁:
        try:
            计算方案()
            画面(None)
            for 日 in ("2026-09-24", "2026-09-25"):
                不参与(日, True)
            模型状态.update(状态="就绪")
        except Exception as e:                       # 失败原因要给用户看到
            模型状态.update(状态="失败", 说明=f"{type(e).__name__}：{e}")


def 建应用(流=None, 预热=True):
    流 = 流 or 流程()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

    @app.middleware("http")
    async def _(请求, 往下):                          # 更新平台后，浏览器不会还用旧页面
        r = await 往下(请求)
        r.headers["Cache-Control"] = "no-cache"
        return r

    if 预热:
        threading.Thread(target=_预热, args=(流,), daemon=True).start()

    @app.exception_handler(输入有误)
    def _(请求, e):
        return JSONResponse(dict(错误=str(e)), 400)

    @app.exception_handler(Exception)
    def _(请求, e):
        return JSONResponse(dict(错误=f"计算出错：{e}"), 500)

    @app.get("/")
    def 首页():
        return HTMLResponse((这里 / "web" / "index.html").read_text(encoding="utf-8").replace("{{园区名}}", 园区名))

    @app.get("/api/state")
    def 状态():
        return dict(模型状态, 有密钥=bool(secrets.读密钥()), 大模型=deepseek.模型名)

    @app.post("/api/key")
    def 填密钥(内容: dict = Body()):
        try:
            secrets.存密钥(str(内容.get("密钥") or ""))
        except ValueError as e:
            raise 输入有误(str(e)) from None
        return dict(有密钥=True)

    @app.get("/api/samples")
    def 样例():
        return [dict(名称=p.stem[2:], 原文=p.read_text(encoding="utf-8").replace("{{园区名}}", 园区名)) for p in sorted((这里 / "samples").glob("*.txt"))]

    def 案件(cid):
        return 流.最新(cid) if cid else None

    def 看(cid):
        """当前时刻的画面。先核对数据库是不是最新，再从表里读。"""
        a = 流.原始(cid) if cid else None
        return a, 画面(a, a["时刻"] if a else 起点, 流.库, 流.情景(cid))

    @app.get("/api/board")
    def 看板(cid: str = ""):
        """六个页面和消息通知共用的数据，只含当前模拟时刻已经有的内容。"""
        with 流.锁:
            return 看(cid)[1]

    @app.get("/api/exec")
    def 回放(cid: str, q: int):
        with 流.锁:
            a = 流.原始(cid)
            return 执行回放(a, a["时刻"], q, 流.库)

    @app.post("/api/scenario")
    def 换情景(内容: dict = Body()):
        """运行监视页的模拟故障。只影响模拟信号，不影响真实值和已经算好的方案。"""
        流.设情景(str(内容.get("cid") or ""), str(内容.get("情景") or ""))
        return 看板(str(内容.get("cid") or ""))

    def 问句(内容):
        问题 = str(内容.get("问题") or "").strip()
        if not 问题 or len(问题) > 300:
            raise 输入有误("问题不能为空，也不能超过300字")
        return 问题, str(内容.get("上一问") or "")[:300]

    @app.post("/api/ask")
    def 提问(内容: dict = Body()):
        问题, 上 = 问句(内容)
        with 流.锁:                                    # 取数时会用到求解器，和流程排队；问大模型时不占锁
            号 = str(内容.get("cid") or "")
            面, a = 看(号)[1], 案件(号)
        return 能源助手.回答(问题, a, 上, 面["时刻"], 面)

    @app.get("/api/assistant")
    def 助手介绍(cid: str = ""):
        return dict(工具=工具.清单(), 方案=工具.方案说明(案件(cid)))

    @app.post("/api/policy")
    def 查政策(内容: dict = Body()):
        return 政策查询.回答(*问句(内容))

    @app.get("/api/policy")
    def 政策文件():
        return 政策查询.文件清单()

    @app.get("/api/tables")
    def 数据表(cid: str = "", name: str = ""):
        with 流.锁:
            编号 = 流.库.同步(*(lambda a: (a, a["时刻"] if a else 起点))(流.原始(cid) if cid else None))
            return 流.库.清单(编号, name or None)

    @app.get("/api/calls")
    def 调用():
        return call_log.调用情况()

    @app.get("/api/cases")
    def 清单():
        return 流.清单()

    @app.post("/api/cases")
    def 新建(内容: dict = Body()):
        return 流.新建(str(内容.get("原文") or ""))

    @app.get("/api/cases/{cid}")
    def 查看(cid: str):
        return 流.查看(cid)

    @app.post("/api/cases/{cid}/advance")
    def 推进(cid: str, 内容: dict = Body()):
        return 流.推进(cid, str(内容.get("到") or ""))

    @app.post("/api/cases/{cid}/continue")
    def 接着算(cid: str):
        return 流.接着算(cid)

    @app.post("/api/cases/{cid}/{step}")
    def 处理(cid: str, step: str, 内容: dict = Body()):
        return 流.处理(cid, step, 内容)

    @app.get("/api/cases/{cid}/preview/{kind}")
    def 预览(cid: str, kind: str):
        return report_center.预览(kind, 流.查看(cid))

    @app.get("/api/cases/{cid}/report/{kind}")
    def 下载(cid: str, kind: str):
        路 = report_center.生成(kind, 流.查看(cid))
        return FileResponse(路, filename=路.name)

    app.mount("/static", StaticFiles(directory=这里 / "web"))
    return app
