"""数据库连接、建表和通用读写。什么时候写什么内容，由 assembly/dr_workflow/ledger.py 决定。"""
import sqlite3
import threading
from datetime import datetime

from ...core.project.clock import 刻, 点
from .schema import 列名, 表
from .view import 视图


class 业务库:
    def __init__(self, 路径=":memory:"):
        self.连 = sqlite3.connect(str(路径), check_same_thread=False, timeout=30)
        self.锁 = threading.RLock()
        with self.连:
            for 名, (_, 列, 键, _) in 表.items():
                旧 = [x[1] for x in self.连.execute(f'pragma table_info("{名}")')]
                if 旧 and 旧 != ["编号", *列名[名], "写入时间"]:             # 旧版本留下的表，列不同就重建，内容会按流程重写
                    self.连.execute(f'drop table "{名}"')
                self.连.execute(f'create table if not exists "{名}"(编号 text not null, ' + ", ".join(f'"{a}" {b}' for a, b, _ in 列) + f", 写入时间 text, primary key({键}))")
            self.连.execute("create table if not exists 同步状态(编号 text primary key, 时刻 text, 流程指纹 text, 方案指纹 text, 方案版本 integer, 数据指纹 text, 行数 text, 写入时间 text)")

    def _写(self, 名, 编号, 行):
        列 = ["编号", *列名[名], "写入时间"]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.连.executemany(f'insert or replace into "{名}" values({",".join("?" * len(列))})', [(编号, *r, now) for r in 行])

    def _删(self, 名, 编号, 条件="", 参=()):
        self.连.execute(f'delete from "{名}" where 编号=?' + (f" and {条件}" if 条件 else ""), (编号, *参))

    def _行数(self, 编号):
        return {名: self.连.execute(f'select count(*) from "{名}" where 编号=?', (编号,)).fetchone()[0] for 名 in 表}

    def 视图(self, 编号):
        return 视图(self, 编号)

    def 查(self, 句, 参=()):
        with self.锁:
            return self.连.execute(句, 参).fetchall()

    def 清单(self, 编号, 名=None, 数=60):
        """给“数据表”页面看：各表行数、最新数据时间、最近写入时间；指定表名时给最新的若干行。"""
        出 = []
        for k, (用, 列, _, 时) in 表.items():
            n, 写, 新 = self.查(f'select count(*), max(写入时间), {"max(" + 时 + ")" if 时 else "null"} from "{k}" where 编号=?', (编号,))[0]
            if 新 and k in ("源荷运行数据", "日内滚动执行"):              # 表里记时段起点，这里写成完整时段
                新 += "—" + ("24:00" if 新.endswith("23:45") else 刻(新[:10], 点(新) + 1)[11:])
            出.append(dict(名称=k, 用途=用, 行数=n, 最新=新, 写入=写))
        if 名 not in 表:
            return dict(表=出, 编号=编号)
        列 = 表[名][1]
        行 = self.查(f'select {",".join(chr(34) + c[0] + chr(34) for c in 列)} from "{名}" where 编号=? order by {"rowid desc" if 表[名][3] else "(方案='当前') desc, rowid" if 名 in ("日前计划", "邀约与方案") else "rowid"} limit ?', (编号, 数))
        return dict(表=出, 编号=编号, 名称=名, 列=[a + (f"/{u}" if u else "") for a, _, u in 列], 行=行)
