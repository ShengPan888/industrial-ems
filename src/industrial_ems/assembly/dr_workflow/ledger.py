"""业务表同步：让 8 张表始终和流程、模拟时间一致。页面、能源助手和报告都从表里取数。

怎样保证不用旧数据：
1. 每次演示有自己的编号，每一行都带编号，不同演示互不混用。
2. 模拟时间走到哪里，就写到哪里；还没到的时段，表里没有。
3. 方案一改，旧方案的行在同一次写入里换掉；要么全部换完，要么一行不动。
4. 每次读取前先核对时间、流程内容和行数，对不上就按流程重新写一遍。
5. 模型或输入数据文件换了，旧编号不能再用，会提示重新演示。
"""
import json
from datetime import datetime, timedelta

from ...core.contracts import 已同意参与, 方案已出
from ...core.errors import 输入有误
from ...core.project.clock import 刻, 响应日, 日终, 点, 算例日, 预测发布
from ...evidence.fingerprint import 内容指纹, 数据指纹
from ...inference.dispatch import 不参与
from ...inference.forecasting import 当天数据
from ...integration.dataquery import 业务库
from ...integration.dataquery.schema import 全天列, 功率列, 核算列, 汇总列, 表
from ...integration.project import 数据

临时编号 = "未办理"
首日, 收邀日 = "2026-09-18", "2026-09-23"            # 基线的参考日从9月18日开始
_运行日 = ["2026-09-22", "2026-09-23", "2026-09-24", "2026-09-25"]
_预测日 = {"2026-09-23": "2026-09-22 18:00", "2026-09-24": 预测发布}


def _浮(x):
    return None if x is None or x != x else float(x)


def _执行名(r):
    r = {k: r[k] for k in r}
    return dict(购电=r["购"], 上网=r["售"], 充电=r["ch"], 放电=r["dis"], 储能电量=r["E"])


def _计划名(a):
    return dict(购电=a["b"], 上网=a["s"], 充电=a["ch"], 放电=a["dis"], 储能电量=a["E"])


class 数据库(业务库):
    def 同步(self, 案, 时刻):
        """让表和流程、模拟时间一致。已经一致就什么都不做。返回编号。"""
        编号, 印 = (案 or {}).get("编号") or 临时编号, 内容指纹({k: v for k, v in (案 or {}).items() if k not in ("时刻", "正在计算", "中断")})
        with self.锁:
            旧 = self.连.execute("select 时刻,流程指纹,方案指纹,方案版本,数据指纹,行数 from 同步状态 where 编号=?", (编号,)).fetchone()
            if 旧 and 旧[4] != 数据指纹():
                if (案 or {}).get("初步方案"):
                    raise 输入有误("模型或数据已更换，这次办理用的是旧数据。请点右下角“重新演示”重新计算")
                旧 = None
            if 旧 and 旧[:2] == (时刻, 印) and json.loads(旧[5]) == self._行数(编号):
                return 编号
            接着 = 旧 and 旧[0] <= 时刻 and json.loads(旧[5]) == self._行数(编号)      # 行数不对或时间倒退，整个重写
            with self.连:                                                       # 一次事务：中途出错就全部撤回
                if not 接着:
                    for 名 in 表:
                        self._删(名, 编号)
                self._写运行(编号, 旧[0] if 接着 else None, 时刻)
                新印, 版 = self._写方案(编号, 案, 时刻, 旧[2] if 接着 else "", 旧[3] if 旧 else 0)
                self._写执行(编号, 案, 时刻)
                self.连.execute("insert or replace into 同步状态 values(?,?,?,?,?,?,?,?)", (编号, 时刻, 印, 新印, 版, 数据指纹(), json.dumps(self._行数(编号)),
                                                                              datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        return 编号

    def _写运行(self, 编号, 从, 到):
        """源荷实际值、预测、9月24日以外各天的运行。只写“从”以后、“到”以前的。"""
        D = 数据()
        if 从 is None:
            P, 价 = D.参数, []
            for h in range(24):
                价 += [("9月购电价", h, float(D.电价[h]), D.电价类型[h])]
            self._写("电价与参数", 编号, 价 + [(k, 0, float(v), "") for k, v in P.items() if isinstance(v, (int, float))] + [("全年用电量", 0, float(D.负荷1h.sum()), "kWh")])
            a = 不参与(收邀日, False)[0]
            self._写计划(编号, "当日计划", _计划名(a), None)
            self._写("邀约与方案", 编号, [("当日计划", 1, 收邀日, *[None] * 5, "", None, *[None] * 6, float(a["C"]), None, a["耗时"], a["求解状态"])])
        日 = datetime.strptime(首日 if 从 is None else 从[:10], "%Y-%m-%d")
        while (d := 日.strftime("%Y-%m-%d")) <= 到[:10]:
            q0, q1 = 点(从) if 从 and 从[:10] == d else 0, 点(到) if 到[:10] == d else 96
            if q1 > q0:
                x = D.取日(d)
                self._写("源荷运行数据", 编号, [(刻(d, q), float(x["光伏"][q]), float(x["负荷"][q])) for q in range(q0, q1)])
                if d in _运行日 and d != 算例日:
                    self._写曲线(编号, "实际", d, _执行名(不参与(d, True)[1]), q0, q1)
            日 += timedelta(days=1)
        for d, 发 in _预测日.items():
            x = 当天数据(d) if 到 >= 发 else None
            if x and (从 is None or 从 < 发):
                self._写("预测结果", 编号, [(k, "日前", 发, 刻(d, 4 * h), _浮(x[k + "短期"][h])) for k in ("光伏", "负荷") for h in range(24)])
            if x and 到 >= f"{d} 00:00":                                    # 起报时刻等于现在的这一次也已发布
                首 = 0 if 从 is None or 从 < f"{d} 00:00" else 点(从) if 从[:10] == d else 96
                末 = 点(到) if 到[:10] == d else 95
                self._写("预测结果", 编号, [(k, "日内", 刻(d, q), 刻(d, q + s), _浮(x[k + "超短期"][q, s])) for k in ("光伏", "负荷") for q in range(首, 末 + 1) for s in range(min(16, 96 - q))])

    def _写曲线(self, 编号, 方案, 日, c, q0, q1):
        减, 补 = (c.get(k, [0.0] * 96) for k in ("削减", "补用电"))
        self._写("日内滚动执行", 编号, [(方案, 刻(日, q), *(float(c[k][q]) for k in 功率列[:4]), float(减[q]), float(补[q]), float(c["储能电量"][q + 1])) for q in range(q0, q1)])

    def _写计划(self, 编号, 方案, c, 能力):
        """24行。日初储能电量都是同一个参数，表里记的是每小时结束时的电量。"""
        减, 补 = (c.get(k, [0.0] * 24) for k in ("削减", "补用电"))
        能 = {x["小时"]: x for x in (能力 or {}).get("逐时", [])}
        日 = 收邀日 if 方案 == "当日计划" else 算例日
        值 = lambda k, h: float(c[k][h]) if c else None
        self._写("日前计划", 编号, [(方案, 刻(日, 4 * h), *(值(k, h) for k in 功率列[:4]), *((float(减[h]), float(补[h])) if c else (None, None)), float(c["储能电量"][h + 1]) if c else None,
                                  *((能[h]["基线负荷"], 能[h]["可中断能力"], 能[h]["可削减功率"], int(能[h]["参与"])) if h in 能 else (None,) * 4)) for h in range(24)])

    def _写方案(self, 编号, 案, 时刻, 旧印, 旧版):
        """限制前、不参与、当前三种方案。当前方案作废或改动时，旧的行先删掉。"""
        初, 新 = (案 or {}).get("初步方案"), 案["方案"] if 方案已出(案) else None
        新印 = 内容指纹([案.get("邀约"), 案.get("现场说明"), 初, 新]) if 案 else ""
        版 = 旧版 + (1 if 新 and 新印 != 旧印 else 0)
        if 新印 != 旧印:
            for 名 in ("日前计划", "邀约与方案"):
                self._删(名, 编号, "方案<>'当日计划'")
            if 初:
                y, a = 案["邀约"], 不参与(算例日, False)[0]
                头 = (y["响应日"], y["开始"], y["结束"], y["功率下限"], y["功率上限"], y["补偿单价"])
                self._写计划(编号, "不参与", _计划名(a), None)
                self._写("邀约与方案", 编号, [("不参与", 1, *头, "", None, *[None] * 6, float(a["C"]), None, a["耗时"], a["求解状态"])])
                for 名, r, v in [("限制前", 初, 1)] + ([("当前", 新, 版)] if 新 else []):
                    p = r.get("日前") or {}
                    self._写计划(编号, 名, p.get("曲线") or {}, r["能力"])
                    self._写("邀约与方案", 编号, [(名, v, *头, (案.get("现场说明") or "") if 名 == "当前" else "", int(r["可以参与"]), _浮(p.get("削减电量")), *(p.get(k) if k == "求解状态" else _浮(p.get(k)) for k in 汇总列[1:]))])
        self._删("审批记录", 编号)
        self._写("审批记录", 编号, [(i + 1, x["时间"], x["谁"], x["事"]) for i, x in enumerate((案 or {}).get("记录") or []) if x["时间"] <= 时刻])
        return 新印, 版

    def _写执行(self, 编号, 案, 时刻):
        """9月24日：参与时写实际运行和不参与的对比，不参与时只写实际运行。"""
        末 = 96 if 时刻 >= 日终 else 点(时刻) if 时刻 >= 响应日 else 0
        if not 案 or not 末:
            return
        已 = self.连.execute('select count(*) from "日内滚动执行" where 编号=? and 方案=? and 时间>=? and 时间<?', (编号, "实际", 响应日, 日终)).fetchone()[0]
        x = (案.get("结果") or {}).get("执行") if 已同意参与(案) else None
        if 已同意参与(案) and not x:
            raise RuntimeError("已同意参与，但还没有日内执行结果，不能写入运行数据")
        if x:
            self._写曲线(编号, "实际", 算例日, x["曲线"], 已, 末)
            self._写曲线(编号, "不参与对比", 算例日, x["曲线_不参与"], 已, 末)
            行 = [(y["时段"], *(float(y[k]) for k in 核算列), *[None] * 4) for y in x["逐时结算"] if (int(y["时段"].split(":")[0]) + 1) * 4 <= 末]
            全 = [("全天", *[None] * 8, *(float(x[k]) for k in 全天列))] if 末 == 96 else []
            self._写("核算结果", 编号, 行 + 全)
        else:
            self._写曲线(编号, "实际", 算例日, _执行名(不参与(算例日, True)[1]), 已, 末)

    def 载入(self, 案):
        """把流程内容里的方案和执行结果，换成从表里读出的数。页面、报告、能源助手用的都是这一份。"""
        if not 案 or not 案.get("初步方案"):
            return 案
        v, 案 = self.视图(案["编号"]), dict(案)
        案["初步方案"] = v.方案("限制前", 案["初步方案"])
        if 方案已出(案):
            案["方案"] = v.方案("当前", 案["方案"])
        if 案.get("结果"):
            案["结果"] = {**案["结果"], "执行": v.执行结果()} if v.全天核算 else 案["结果"]
        return 案
