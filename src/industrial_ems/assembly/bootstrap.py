"""命令行总入口。安装后运行 industrial-ems --help 查看用法。"""
import argparse
import sys

from .. import __version__
from ..core.errors import 输入有误


def _解析器():
    p = argparse.ArgumentParser(prog="industrial-ems", description="工业园区源荷预测、优化调度与需求响应平台")
    p.add_argument("--version", action="version", version=__version__)
    s = p.add_subparsers(dest="命令", required=True, metavar="命令")
    a = s.add_parser("serve", help="启动网页平台")
    a.add_argument("--port", type=int, help="端口，默认从 8765 起找空闲的")
    a.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    a = s.add_parser("forecast", help="光伏、负荷预测")
    a.add_argument("time", help='日期 2026-09-24（日前），或起报时刻 "2026-09-24 14:00"（日内）')
    a.add_argument("-o", "--output", help="存成 CSV")
    a = s.add_parser("dispatch", help="算一次考虑需求响应的优化调度")
    a.add_argument("--limit", action="append", default=[], metavar="小时=kW", help="生产限制，可以写多次，例如 --limit 15=0")
    a.add_argument("--price", type=float, default=4.0, help="补偿单价，元/kWh")
    a.add_argument("--min-kw", type=float, default=100.0, help="邀约功率下限")
    a.add_argument("--max-kw", type=float, default=200.0, help="邀约功率上限")
    a.add_argument("--day-ahead-only", action="store_true", help="只算日前，不做日内滚动优化")
    s.add_parser("doctor", help="检查运行环境")
    a = s.add_parser("kb", help="管理政策标准知识库")
    k = a.add_subparsers(dest="动作", required=True, metavar="动作")
    k.add_parser("list", help="列出内置和自己导入的文件")
    b = k.add_parser("import", help="导入自己合法取得的 txt、md 或 pdf")
    b.add_argument("file")
    b.add_argument("--title", help="文件名称，回答里会引用，默认用文件名")
    k.add_parser("remove", help="删除自己导入的文件").add_argument("title")
    return p


def _知识库(a):
    from ..integration.rag import importer
    from .energy_assistant.policy import 文件清单
    if a.动作 == "import":
        print(f"已导入 {importer.导入(a.file, a.title)} 个片段。平台正在运行的话，重新启动后生效。")
    elif a.动作 == "remove":
        importer.删除(a.title)
        print("已删除。平台正在运行的话，重新启动后生效。")
    else:
        for x in 文件清单()["类别"]:
            print(x["名称"], *(f"  {f}" for f in x["文件"]), sep="\n")


def main(参数=None):
    a = _解析器().parse_args(参数)
    try:                                     # 用到哪个功能才载入哪个，--help 不用等模型
        if a.命令 == "serve":
            from .platform.server import 启动
            启动(a.port, not a.no_browser)
        elif a.命令 == "doctor":
            from .doctor import 自检
            return 自检()
        elif a.命令 == "kb":
            _知识库(a)
        elif a.命令 == "forecast":
            from .runtime import 运行预测
            t = 运行预测(a.time)
            if a.output:
                t.to_csv(a.output, encoding="utf-8-sig", float_format="%.2f")
                print("已保存", a.output)
            else:
                print(t.round(1).to_string())
        else:
            from .dispatch_runtime import 摘要, 运行调度
            print(摘要(运行调度(a.limit, not a.day_ahead_only, 补偿单价=a.price, 功率下限=a.min_kw, 功率上限=a.max_kw)))
    except (输入有误, ValueError) as e:
        print(f"输入有误：{e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
