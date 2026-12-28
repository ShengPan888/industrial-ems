"""随机搜索 CNN-LSTM 的超参数，只看验证集误差。
运行：python tune.py [次数]     默认 16 组，结果写入 model/best_params.json"""
import json
import sys

import numpy as np

import config as C
from train import train

空间 = dict(conv_width=[8, 16, 32], kernel_size=[3, 5], hidden_size=[32, 64, 96], dropout=[0.1, 0.2, 0.3],
          learning_rate=[3e-4, 1e-3, 2e-3, 3e-3], weight_decay=[0.0, 1e-5, 1e-4], batch_size=[16, 32])


def main():
    次, rng, 记 = int(sys.argv[1]) if len(sys.argv) > 1 else 16, np.random.default_rng(C.SEED), []
    for i in range(次):
        p = {k: v[int(rng.integers(len(v)))] for k, v in 空间.items()}
        rmse, 轮, *_ = train(p, quiet=True)
        记.append(dict(params=p, val_rmse_kw=round(float(rmse), 2), best_epoch=轮))
        print(f"{i + 1:2d}/{次}  验证集 RMSE {rmse:7.2f} kW  {p}", flush=True)
    优 = min(记, key=lambda x: x["val_rmse_kw"])
    C.BEST_PARAMS.parent.mkdir(exist_ok=True)
    C.BEST_PARAMS.write_text(json.dumps({**优, "trials": 记}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("选定", 优)


if __name__ == "__main__":
    main()
