# 常见问题

**安装提示 `[WinError 3]` 或 `Failed to build industrial-ems`**
先确认已经完整解压。某些 Windows 环境会限制完整文件路径长度。把源码包解压到较短且可写的路径（例如 `C:\Projects\industrial-ems`），不要复制旧的 `.venv`，再运行 `install.bat`。如果仍失败，查看错误前几行，确认包源可用并检查 Python 版本。

**提示需要 Python 3.12**
代码用了 3.12 的语法。建议选用 64 位 Python 3.12 或 3.13。在新解压的干净目录运行安装脚本，不沿用旧机器的虚拟环境。

**安装时提示 `OSError: [Errno 2] No such file or directory: ...pip-unpack...`**
将项目解压至路径较短的本地可写目录，确认磁盘空间充足、网络正常。检查安全软件的拦截记录后重试。详细错误可在 PowerShell 按[手动安装步骤](installation.md)查看。

**安装 PyTorch 很慢或占空间很大**
只有训练模型才需要它，运行平台不用装。Linux 默认会装带 CUDA 的版本，没有显卡就先运行 `pip install torch --index-url https://download.pytorch.org/whl/cpu`，再装 `.[train]`。

**Windows 上提示 `access violation reading 0x0000000000000000`**
PyTorch、LightGBM、XGBoost 在 Windows 的同一个程序里会因为多线程运行库冲突而崩溃。平台已经不使用这三个库，更新到最新代码即可。训练脚本把它们分在不同的进程里运行。

**Gurobi 报 “Model too large for size-limited license”**
自带许可最多 2000 个变量、2000 条约束。默认算例远小于这个规模；自己加大模型后才会遇到，需要申请 Gurobi 许可，高校可以免费申请学术许可。

**Gurobi 报许可证过期或找不到**
电脑上有别的 `gurobi.lic` 时会优先使用它。更新该许可，或暂时改名让程序使用自带的许可。

**页面显示“智能服务暂时连不上”**
没有填密钥、密钥不对、余额不足或网络不通。`industrial-ems doctor` 可以查看密钥是否已设置。不影响预测、优化和办理流程。

**第一次打开要等很久**
启动时要载入模型并算一遍，正常是几秒到半分钟。

**提示“模型或数据已更换”**
重新训练或更新版本后，旧的办理不能继续。请点右下角“重新演示”。如需单独保留旧记录，请停止服务后备份完整 `runtime/`，也可用 `INDUSTRIAL_EMS_HOME` 指向一个新的空目录。

**为什么只能算 9 月 24 日**
流程里的时间节点、消息和页面文字都围绕这一个算例日编写，见 `core/project/clock.py`。预测命令可以用于其他日期。

**结果和回归基准不符**
先看 `industrial-ems doctor` 里的软件版本。重新训练过模型，或 Gurobi 在多个等价最优解里选了另一个，都可能引起小的差别。

**Windows 上中文显示成乱码**
用 `scripts/windows/` 里的脚本启动，它们已经设置 UTF-8。自己开终端时先运行 `chcp 65001` 和 `set PYTHONUTF8=1`。

**端口被占用**
默认从 8765 起找空闲端口，也可以用 `industrial-ems serve --port 9000`。

**能给局域网里的其他人用吗**
不能。平台没有登录和权限控制，只接受本机访问，请不要改成对外开放。
