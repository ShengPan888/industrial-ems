"""只读视图：页面、能源助手和报告用的数字都从这里取。"""
from functools import cached_property

import numpy as np

from ...core.project.clock import 刻, 点, 算例日
from ...domains.dispatch.replay import 能碳指标
from .schema import 全天列, 功率列, 核算列, 汇总列


class 视图:
    """某个编号的数据。只读表，不碰模型和流程；同一次取数里重复用到的只查一遍。"""

    def __init__(self, 库, 编号):
        self.库, self.编号, self._存 = 库, 编号, {}

    def _取(self, 键, 句, 参=()):
        if 键 not in self._存:
            self._存[键] = self.库.查(句, (self.编号, *参))
        return self._存[键]

    @cached_property
    def 参数(self):
        return {k: v for k, v in self._取("参", 'select 项目,数值 from "电价与参数" where 编号=? and 项目<>\'9月购电价\'')}

    @cached_property
    def 电价(self):
        r = self._取("价", 'select 数值,说明 from "电价与参数" where 编号=? and 项目=\'9月购电价\' order by 序号')
        return np.array([x[0] for x in r]), [x[1] for x in r]

    def 源荷(self, 日):
        r = np.array(self._取(("源", 日), 'select 光伏出力,负荷 from "源荷运行数据" where 编号=? and 时间>=? and 时间<? order by 时间', (f"{日} 00:00", 刻(日, 96))), float).reshape(-1, 2)
        return dict(光伏=r[:, 0], 负荷=r[:, 1])

    def 运行(self, 日, 方案="实际"):
        r = np.array(self._取(("行", 日, 方案), f'select {",".join(功率列)} from "日内滚动执行" where 编号=? and 方案=? and 时间>=? and 时间<? order by 时间', (方案, f"{日} 00:00", 刻(日, 96))), float).reshape(-1, len(功率列))
        c = {k: r[:, i] for i, k in enumerate(功率列)}
        c["储能电量"] = np.concatenate([[self.参数["E0"]], c["储能电量"]])
        return c

    def 日前预测(self, 对象, 日):
        return np.array([x[0] for x in self._取(("短", 对象, 日), 'select 预测功率 from "预测结果" where 编号=? and 对象=? and 类型=\'日前\' and 目标时间>=? and 目标时间<? order by 目标时间', (对象, f"{日} 00:00", 刻(日, 96)))], float)

    def 日内预测(self, 对象, 日):
        """第q行是第q次起报，还没起报的为空。"""
        a = np.full((96, 16), np.nan)
        for 发, 标, v in self._取(("超", 对象, 日), 'select 发布时间,目标时间,预测功率 from "预测结果" where 编号=? and 对象=? and 类型=\'日内\' and 发布时间>=? and 发布时间<?', (对象, f"{日} 00:00", 刻(日, 96))):
            q = 点(发)
            a[q, 点(标) - q] = np.nan if v is None else v
        return a

    def 计划(self, 方案):
        r = self._取(("计", 方案), f'select {",".join(功率列)} from "日前计划" where 编号=? and 方案=? order by 时段', (方案,))
        if len(r) != 24 or r[0][0] is None:
            return None
        c = {k: [x[i] for x in r] for i, k in enumerate(功率列)}
        c["储能电量"] = [self.参数["E0"]] + c["储能电量"]
        return c

    def 汇总(self, 方案):
        r = self._取(("汇", 方案), f'select 版本,可以参与,{",".join(汇总列)} from "邀约与方案" where 编号=? and 方案=?', (方案,))
        return dict(zip(("版本", "可以参与", *汇总列), r[0])) if r else None

    def 方案(self, 名, 原):
        """按流程里方案的样子拼回来，数字全部来自表。"""
        h, c, 能 = self.汇总(名), self.计划(名), {}
        for t, *x in self._取(("能", 名), 'select 时段,基线负荷,可中断能力,可削减功率,是否响应 from "日前计划" where 编号=? and 方案=? and 基线负荷 is not null', (名,)):
            能[int(t[11:13])] = dict(基线负荷=x[0], 可中断能力=x[1], 可削减功率=x[2], 参与=bool(x[3]))
        出 = {**原, "可以参与": bool(h["可以参与"]), "能力": {**原["能力"], "可以参与": bool(h["可以参与"]), "逐时": [{**x, **能[x["小时"]]} for x in 原["能力"]["逐时"]]}}
        if c and 原.get("日前"):
            出["日前"] = {"协议响应量": {t: c["削减"][int(t)] for t in 原["日前"]["协议响应量"]}, "削减电量": h["响应电量"], **{k: h[k] for k in 汇总列[1:]},
                       "曲线": c, "曲线_不参与": {k: v for k, v in self.计划("不参与").items() if k not in ("削减", "补用电")},
                       "设备": 原["日前"]["设备"], "补用电量": float(sum(c["补用电"]))}
        return 出

    @cached_property
    def 逐时核算(self):
        r = self._取("核", f'select 时段,{",".join(核算列.values())} from "核算结果" where 编号=? and 时段<>\'全天\' order by cast(时段 as integer)')
        return [dict(zip(("时段", *核算列), x)) for x in r]

    @cached_property
    def 全天核算(self):
        r = self._取("全", f'select {",".join(全天列)} from "核算结果" where 编号=? and 时段=\'全天\'')
        return dict(zip(全天列, r[0])) if r else None

    def 账(self, c, 点数=96):
        """前“点数”个15 min的电量、费用和碳排放。c为15 min曲线。"""
        P, 价 = self.参数, np.repeat(self.电价[0], 4)[:点数]
        取 = {k: np.asarray(c[k], float)[:点数] for k in 功率列[:4]}
        量 = lambda a: float(a.sum() / 4)
        购费, 收, 损 = 量(价 * 取["购电"]), P["c上网"] * 量(取["上网"]), P["c损耗"] * 量(取["充电"] + 取["放电"])
        return dict(购电量=量(取["购电"]), 上网电量=量(取["上网"]), 充电量=量(取["充电"]), 放电量=量(取["放电"]), 购电费=购费, 上网收入=收, 储能损耗费=损,
                    运行费用=购费 - 收 + 损, 碳排放=量(取["购电"]) * P["碳因子"])

    def 执行结果(self):
        实, 比, 计 = self.运行(算例日), self.运行(算例日, "不参与对比"), self.计划("当前")
        无, 源 = self.计划("不参与"), self.源荷(算例日)

        def 汇(c, p):
            a = self.账(c)
            净 = np.repeat(np.array(p["购电"]) - np.array(p["上网"]), 4)
            return dict(费用=a["运行费用"], 购电费=a["购电费"], 上网收入=a["上网收入"], 损耗费=a["储能损耗费"], 购电量=a["购电量"], 上网电量=a["上网电量"], 充电量=a["充电量"], 放电量=a["放电量"],
                        偏差电量=float(np.abs(c["购电"] - c["上网"] - 净).sum() / 4), 碳排放=a["碳排放"],
                        **能碳指标((源["负荷"] - c["削减"] + c["补用电"]).sum() / 4, a["购电量"], 源["光伏"].sum() / 4, a["上网电量"]))
        列 = lambda c, *去: {k: v.tolist() for k, v in c.items() if k not in 去}
        return dict(不参与=汇(比, 无), 参与=汇(实, 计), **self.全天核算, 逐时结算=self.逐时核算, 曲线=列(实), 曲线_不参与=列(比, "削减", "补用电"))
