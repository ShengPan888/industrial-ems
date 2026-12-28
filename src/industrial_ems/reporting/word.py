"""Word 排版工具，以及两张单子共用的内容。"""
from ..core.errors import 输入有误
from ..core.project.settings import 园区名
from ..integration.storage.files import 存文档

声明 = "本单为研究用模拟材料，邀约、处理人和执行过程均为模拟，光伏、负荷和气象为合成数据。"


def 段(t):
    return f"{int(t)}:00—{int(t) + 1}:00"


def 数(x, n=1):
    return f"{0 if abs(x) < 0.5 * 10 ** -n else x:.{n}f}"


def 内容(文档):
    """把Word内容按顺序取出来，供网页预览。预览和下载用的是同一份内容。"""
    出 = []
    for x in 文档.iter_inner_content():
        if hasattr(x, "rows"):
            出.append(dict(类="表", 行=[[c.text for c in r.cells] for r in x.rows]))
        elif x.text.strip():
            出.append(dict(类={"Title": "标题", "Heading 1": "小标题"}.get(x.style.name, "正文"), 文=x.text))
    return 出


class 单据:
    def __init__(self, 标题):
        try:
            from docx import Document
        except ImportError:
            raise 输入有误("缺少生成Word的程序，请安装 python-docx") from None
        from docx.enum.text import WD_ALIGN_PARAGRAPH as 齐
        from docx.shared import Cm, Pt
        self.Pt, self.Cm, self.齐 = Pt, Cm, 齐
        self.d = d = Document()
        页 = d.sections[0]
        页.page_width, 页.page_height = Cm(21), Cm(29.7)
        页.left_margin = 页.right_margin = Cm(2.5)
        页.top_margin = 页.bottom_margin = Cm(2.2)
        self._字体(d.styles["Normal"], "宋体", 11)
        for 名, 号 in (("Title", 18), ("Heading 1", 13)):
            self._字体(d.styles[名], "黑体", 号)
        d.styles["Heading 1"].paragraph_format.space_before = Pt(12)
        d.styles["Heading 1"].paragraph_format.space_after = Pt(5)
        d.core_properties.title, d.core_properties.author = 标题, 园区名 + "微电网能量管理平台"
        p = d.add_paragraph(标题, style="Title")
        p.alignment = 齐.CENTER
        框 = p._p.get_or_add_pPr().find(self._名("pBdr")) if p._p.pPr is not None else None
        if 框 is not None:
            框.getparent().remove(框)
        边 = d.styles["Title"].element.pPr.find(self._名("pBdr"))
        if 边 is not None:
            边.getparent().remove(边)

    @staticmethod
    def _名(x):
        from docx.oxml.ns import qn
        return qn("w:" + x)

    def _字体(self, 式, 中, 号):
        from docx.shared import RGBColor
        式.font.name, 式.font.size, 式.font.color.rgb = "Times New Roman", self.Pt(号), RGBColor(0, 0, 0)
        f = 式.element.get_or_add_rPr().get_or_add_rFonts()
        for k in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            f.attrib.pop(self._名(k), None)
        f.set(self._名("eastAsia"), 中)
        f.set(self._名("ascii"), "Times New Roman")
        f.set(self._名("hAnsi"), "Times New Roman")

    def 题(self, s):
        self.d.add_heading(s, 1)

    def 文(self, s, 小=False):
        p = self.d.add_paragraph()
        r = p.add_run(s)
        if 小:
            r.font.size = self.Pt(9.5)
        p.paragraph_format.space_after = self.Pt(4)

    def 表(self, 头, 行, 宽, 数列=()):
        t = self.d.add_table(rows=0, cols=len(头), style="Table Grid")
        t.autofit = False
        for i, 列 in enumerate([头] + list(行)):
            格 = t.add_row().cells
            for j, x in enumerate(列):
                格[j].width, 格[j].vertical_alignment = self.Cm(宽[j]), 1
                p = 格[j].paragraphs[0]
                p.paragraph_format.space_before = p.paragraph_format.space_after = self.Pt(2)
                p.alignment = self.齐.CENTER if i == 0 else self.齐.RIGHT if j in 数列 else self.齐.LEFT
                r = p.add_run(str(x))
                r.font.size, r.bold = self.Pt(10), i == 0
            行属 = t.rows[-1]._tr.get_or_add_trPr()
            行属.append(行属.makeelement(self._名("cantSplit"), {}))
            if i == 0:
                行属.append(行属.makeelement(self._名("tblHeader"), {}))
        for j, w in enumerate(宽):
            t.columns[j].width = self.Cm(w)
        空 = self.d.add_paragraph().paragraph_format          # Word要求两个表之间有一行，压到最低
        空.space_after, 空.line_spacing = self.Pt(0), self.Pt(6)

    def 存(self, 名):
        return 存文档(self.d, 名)


def 记录(s, 开头):
    """取最后一条相应的处理记录，用来写处理人和时间。"""
    return next((x for x in reversed(s["记录"]) if x["事"].startswith(开头)), dict(谁="—", 时间="—", 事=""))


def 抬头(单, s):
    y, 发 = s["邀约"], s["解析"]["字段"]
    单.表(["项目", "内容", "项目", "内容"], [
        ["办理编号", "DR-20260924-" + s["编号"][-4:], "发布单位", 发["发布方"]["值"] or "未写明"],
        ["响应日期", y["响应日"], "响应时段", f"{y['开始']}:00—{y['结束']}:00"],
        ["功率范围", f"{y['功率下限']:g}—{y['功率上限']:g} kW", "补偿单价", f"{y['补偿单价']:g} 元/kWh"]], [2.4, 5.6, 2.4, 5.6])
