"""办理需求响应：新建、查看、推进时间、处理一步。

平台用模拟时间推进，进度存在 runtime/platform.db，关掉程序再打开还能接着办。
"""
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from ...core.errors import 输入有误
from ...core.project.clock import 加分, 响应日, 日终, 核算时刻, 起点, 预测发布
from ...core.project.paths import 库文件
from ...integration.datasource.telemetry import 情景表
from .forms import 检查填写
from .graph import 建图
from .ledger import 数据库
from .monitor import 监视页


class 流程:
    def __init__(self, 库=库文件):
        库 = Path(库)
        库.parent.mkdir(parents=True, exist_ok=True)
        self.连接 = sqlite3.connect(str(库), check_same_thread=False)
        self.连接.execute("create table if not exists 邀约清单(编号 text primary key, 时间 text, 标题 text, 时刻 text)")
        self.连接.execute("create table if not exists 监视情景(编号 text primary key, 情景 text, 起 text)")
        self.连接.commit()
        self.图 = 建图().compile(checkpointer=SqliteSaver(self.连接))
        self.库 = 数据库(库)                           # 8张业务表，和流程进度在同一个文件里
        self.锁 = threading.RLock()                 # 一次只办一步，防止重复点击和同时求解
        self.正在办 = ""

    def _设(self, 编号):
        return {"configurable": {"thread_id": 编号}}

    def 新建(self, 原文):
        原文 = 原文.strip()
        if not 原文 or len(原文) > 5000:
            raise 输入有误("邀约原文不能为空，也不能超过5000字")
        with self.锁:
            编号 = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid4().hex[:4]
            with self.连接:
                self.连接.execute("insert into 邀约清单 values(?,?,?,?)", (编号, datetime.now().strftime("%Y-%m-%d %H:%M"), 原文.splitlines()[0][:40], 起点))
                self.连接.execute("insert or replace into 监视情景 select ?,情景,起 from 监视情景 where 编号=''", (编号,))
                self.连接.execute("delete from 监视情景 where 编号=''")
            self._走(编号, dict(原文=原文, 时刻=起点, 状态="新建", 记录=[]))
            return self.查看(编号)

    def 情景(self, 编号):
        """运行监视里选的模拟故障和它的开始时刻。还没新建办理时编号为空。"""
        return self.连接.execute("select 情景,起 from 监视情景 where 编号=?", (编号,)).fetchone() or ("正常", "")

    def 设情景(self, 编号, 名):
        if 名 not in 情景表:
            raise 输入有误("没有这个情景")
        with self.锁, self.连接:
            self.连接.execute("insert or replace into 监视情景 values(?,?,?)", (编号, 名, self.原始(编号)["时刻"] if 编号 else 起点))

    def 不可信设备(self, 编号):
        """按运行监视的诊断，现在哪些动辅设备的数据不能直接用。"""
        s = self.原始(编号)
        return 监视页(self.库.视图(self.库.同步(s, s["时刻"])), s, s["时刻"], self.情景(编号))["不可信设备"]

    def _走(self, 编号, 输入):
        self.正在办 = 编号
        try:
            self.图.invoke(输入, self._设(编号))
        finally:
            self.正在办 = ""

    def 清单(self):
        行 = self.连接.execute("select 编号,时间,标题 from 邀约清单 order by 编号 desc limit 30").fetchall()
        return [dict(编号=a, 时间=b, 标题=c, 状态=self.原始(a)["状态"]) for a, b, c in 行]

    def 原始(self, 编号):
        """流程里的全部内容，包括模拟时间还没到、不能给人看的执行结果。只供程序内部使用。"""
        快, 行 = self.图.get_state(self._设(编号)), self.连接.execute("select 时刻 from 邀约清单 where 编号=?", (编号,)).fetchone()
        if not 快.values or not 行:
            raise 输入有误("没有这份邀约")
        停 = [i.value for t in 快.tasks for i in t.interrupts]
        在办 = 编号 == self.正在办
        return dict(快.values, 编号=编号, 时刻=行[0], 等待=停[0] if 停 and not 在办 else "", 正在计算=在办, 中断=bool(快.next and not 停 and not 在办))

    def 最新(self, 编号):
        """先让数据库和流程、模拟时间对齐，再从表里取方案和结果。正在计算或中断时不动数据库。"""
        with self.锁:
            s = self.原始(编号)
            if s["正在计算"] or s["中断"]:
                return s
            self.库.同步(s, s["时刻"])
            return self.库.载入(s)

    def 查看(self, 编号):
        """按模拟时间过滤：24日结束前看不到执行结果，25日8:30前不能核算。"""
        s = self.最新(编号)
        if s["时刻"] < 日终:
            s.pop("结果", None)
        if s["等待"] == "确认核算" and s["时刻"] < 核算时刻:
            s["等待"] = "等待核算"
        return s

    def _设时刻(self, 编号, 时刻):
        with self.连接:
            self.连接.execute("update 邀约清单 set 时刻=? where 编号=?", (时刻, 编号))

    def 推进(self, 编号, 到):
        """把模拟时间往前推。该办的事没办完，时间不能越过去。"""
        with self.锁:
            s = self.原始(编号)
            try:
                对 = datetime.strptime(到, "%Y-%m-%d %H:%M")
            except (TypeError, ValueError):
                raise 输入有误("时间格式不对") from None
            if 到 <= s["时刻"] or 到 > 核算时刻 or 对.minute % 5:
                raise 输入有误("只能往后推进，最晚到9月25日8:30")
            等 = s["等待"]
            if 等 == "等待预测发布":
                if 到 != 预测发布:
                    raise 输入有误("下一个时间点是9月23日18:00")
                self._走(编号, Command(resume=dict(时刻=到)))
            elif 等 == "等待响应日" and 到 >= 响应日:
                self._走(编号, Command(resume=dict(时刻=响应日)))
            elif 等 not in ("等待响应日", "确认核算") and not s["状态"].startswith("结束"):
                raise 输入有误("请先办完当前这一步")
            self._设时刻(编号, 到)
            return self.查看(编号)

    def 接着算(self, 编号):
        """上次在计算中途关掉了程序，从断的那一步接着算。"""
        with self.锁:
            if self.查看(编号)["中断"]:
                self._走(编号, None)
            return self.查看(编号)

    def 处理(self, 编号, 步骤, 内容):
        """人处理完一步后继续。先检查填得对不对，对了才往下走。"""
        with self.锁:
            s = self.查看(编号)
            if s["等待"] != 步骤:
                raise 输入有误("这一步已经处理过了，请刷新页面")
            答 = 检查填写(s, 步骤, 内容, self.不可信设备(编号) if 步骤 == "主管确认" else ())
            答["时刻"] = min(加分(s["时刻"], {"核对邀约": 10, "写现场说明": 5, "主管确认": 10, "负责人决定": 10, "确认核算": 15}[步骤]),
                           核算时刻[:-5] + "09:00" if 步骤 == "确认核算" else "2026-09-23 18:59")
            self._走(编号, Command(resume=答))
            self._设时刻(编号, max(答["时刻"], self.原始(编号)["时刻"], self.图.get_state(self._设(编号)).values["时刻"]))
            return self.查看(编号)
