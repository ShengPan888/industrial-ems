"""从头复现：生成数据 → 训练四个模型 → 整理平台文件 → 评价。
运行：python training/run_all.py            用已选定的超参数，两核 CPU 约 3 分钟
      python training/run_all.py --tune     连超参数搜索一起重做，两核 CPU 约 20 分钟
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
调 = "--tune" in sys.argv


def 跑(文件, *参):
    print(f"\n=== {文件} {' '.join(参)}", flush=True)
    f = ROOT / 文件
    if subprocess.call([sys.executable, f.name, *参], cwd=f.parent):
        sys.exit(f"{文件} 运行失败")


跑("generate_data.py")
if 调:
    跑("pv/day_ahead/tune.py", "12")
for f in ("pv/day_ahead/train.py", "pv/day_ahead/predict.py", "pv/intraday/train.py", "pv/intraday/weights.py", "pv/intraday/predict.py"):
    跑(f)
for f in ("load/day_ahead.py", "load/intraday.py"):
    跑(f, *(["--tune"] if 调 else []))
跑("build_assets.py")
跑("evaluate.py")
