"""训练 CNN-LSTM 光伏日前预测模型。
运行：python train.py      用 model/best_params.json 里的超参数训练，存为 model/best_model.pt
训练集更新权重，验证集决定学习率、早停和保存，测试集不参与。换软件版本或硬件，结果可能略有差别。"""
import random

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

import config as C
from data import fit_scaler, load_samples, loss_scales
from model import CNNLSTM, ramp_loss


def train(p, quiet=False):
    """p 为超参数字典。返回 (验证集RMSE/kW, 最优轮次, 权重, 均值, 标准差)。"""
    # 固定随机种子
    random.seed(C.SEED); np.random.seed(C.SEED); torch.manual_seed(C.SEED)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    # ---------- 1. 准备数据 ----------
    s = load_samples()
    mean, scale = fit_scaler(s)
    sigma_p, sigma_r = loss_scales(s)
    ratio = (sigma_p / sigma_r) ** 2
    if not quiet:
        print(f"σp = {sigma_p:.5f}，σr = {sigma_r:.5f}，(σp/σr)² = {ratio:.4f}")

    def tensors(name):
        k = s["usable"] & (s["split"] == name)
        x = torch.tensor((s["X"][k] - mean) / scale, dtype=torch.float32)             # 特征标准化
        mask = torch.tensor(np.isfinite(s["obs"][k]), dtype=torch.float32)            # 标签有效性标记
        y = torch.tensor(np.nan_to_num(s["obs"][k]) / C.CAPACITY_KW, dtype=torch.float32)   # 目标按装机容量缩放
        if not quiet:
            print(f"{name}：{len(x)} 个日样本，{int(mask.sum())} 个有效小时")
        return x, y, mask

    train = DataLoader(TensorDataset(*tensors("训练集")), batch_size=p["batch_size"], shuffle=True,
                       generator=torch.Generator().manual_seed(C.SEED))
    xv, yv, mv = (t.to(device) for t in tensors("验证集"))

    # ---------- 2. 模型与优化器 ----------
    net = CNNLSTM(p["conv_width"], p["kernel_size"], p["hidden_size"], p["dropout"]).to(device)
    opt = torch.optim.Adam(net.parameters(), lr=p["learning_rate"], weight_decay=p["weight_decay"])
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, factor=C.LR_FACTOR, patience=C.LR_PATIENCE, min_lr=C.MIN_LR)

    # ---------- 3. 训练：测试集不参与 ----------
    best, best_epoch, best_state = np.inf, 0, None
    for epoch in range(1, C.MAX_EPOCHS + 1):
        net.train()
        for x, y, m in train:
            x, y, m = x.to(device), y.to(device), m.to(device)
            opt.zero_grad()
            loss, _ = ramp_loss(net(x), y, m, ratio, C.RAMP_LAMBDA)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), C.GRAD_CLIP)    # 梯度裁剪
            opt.step()

        net.eval()
        with torch.no_grad():
            vloss, vmse = ramp_loss(net(xv), yv, mv, ratio, C.RAMP_LAMBDA)
        sched.step(vloss.item())                       # 学习率依据验证集总损失调整
        if vmse.item() < best:                         # 早停和保存依据验证集均方误差
            best, best_epoch = vmse.item(), epoch
            best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
        if epoch % 10 == 0 and not quiet:
            print(f"第 {epoch:3d} 轮  验证集 RMSE {np.sqrt(vmse.item()) * C.CAPACITY_KW:7.2f} kW  学习率 {opt.param_groups[0]['lr']:.2e}")
        if epoch - best_epoch >= C.STOP_PATIENCE:
            break

    return np.sqrt(best) * C.CAPACITY_KW, best_epoch, best_state, mean, scale


PARAMS = dict(conv_width=C.CONV_WIDTH, kernel_size=C.KERNEL_SIZE, hidden_size=C.HIDDEN_SIZE, dropout=C.DROPOUT,
              learning_rate=C.LEARNING_RATE, weight_decay=C.WEIGHT_DECAY, batch_size=C.BATCH_SIZE)


def main():
    rmse, epoch, state, mean, scale = train(PARAMS)
    C.MODEL.parent.mkdir(exist_ok=True)
    torch.save({"feature_names": C.FEATURES, "params": PARAMS, "capacity_kw": C.CAPACITY_KW, "best_epoch": epoch,
                "model_state": state, "mean": torch.tensor(mean), "scale": torch.tensor(scale)}, C.MODEL)
    print(f"最优轮次 {epoch}，验证集 RMSE {rmse:.2f} kW，已保存 {C.MODEL.name}")


if __name__ == "__main__":
    main()
