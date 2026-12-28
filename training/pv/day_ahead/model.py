"""网络结构和训练用的损失函数。平台用 numpy 做同样的前向计算，见 integration/models/pv/network.py。"""
from torch import nn


class CNNLSTM(nn.Module):
    """输入 [样本数, 24, 14]，输出 [样本数, 24]（经容量缩放的出力）"""

    def __init__(self, conv_width=16, kernel_size=3, hidden_size=96, dropout=0.2):
        super().__init__()
        # 两层一维时间卷积：每层依次为 卷积 → 批量归一化 → ReLU；两端补零，保持 24 个时间位置
        self.conv = nn.Sequential(
            nn.Conv1d(14, conv_width, kernel_size, padding=kernel_size // 2),
            nn.BatchNorm1d(conv_width),
            nn.ReLU(),
            nn.Conv1d(conv_width, conv_width * 2, kernel_size, padding=kernel_size // 2),
            nn.BatchNorm1d(conv_width * 2),
            nn.ReLU(),
        )
        self.dropout = nn.Dropout(dropout)
        # 两级 LSTM：32 → 96 → 48
        self.lstm1 = nn.LSTM(conv_width * 2, hidden_size, batch_first=True)
        self.lstm2 = nn.LSTM(hidden_size, hidden_size // 2, batch_first=True)
        # 共享线性输出层：24 个时刻共用同一组权重
        self.head = nn.Linear(hidden_size // 2, 1)

    def forward(self, x):
        x = self.conv(x.transpose(1, 2)).transpose(1, 2)   # 卷积要求通道在前，算完再换回 [样本, 时刻, 通道]
        x, _ = self.lstm1(self.dropout(x))
        x, _ = self.lstm2(self.dropout(x))
        return self.head(self.dropout(x)).squeeze(-1)


def ramp_loss(pred, target, mask, ratio, lam):
    """掩码均方误差 + 爬坡误差
    pred、target：缩放后的预测值与目标值；mask：标签有效为 1、无效为 0
    ratio：(σp/σr)²，平衡两项损失的量级；lam：爬坡损失权重 λ
    返回 总损失、逐点误差"""
    point = (mask * (pred - target) ** 2).sum() / mask.sum().clamp(min=1)
    # 相邻两小时标签都有效时才计算爬坡误差；差分只在同一日内进行
    pair = mask[:, 1:] * mask[:, :-1]
    diff = (pred[:, 1:] - pred[:, :-1]) - (target[:, 1:] - target[:, :-1])
    ramp = (pair * diff ** 2).sum() / pair.sum().clamp(min=1)
    return point + lam * ratio * ramp, point
