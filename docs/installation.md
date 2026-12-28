# 安装和启动

## 需要什么

| 项目 | 要求 |
|---|---|
| Python | 推荐 64 位 Python 3.12 或 3.13 |
| 系统 | 提供 Windows 双击脚本和 Linux 命令行步骤。macOS 未实测 |
| 硬件 | 普通 CPU 即可，不需要 GPU；内存建议 4 GB 以上 |
| 磁盘 | 运行平台约 0.6 GB；重新训练模型另需 1—6 GB，主要是 PyTorch |
| Gurobi | pip 安装的 gurobipy 自带限规模许可（2000 个变量、2000 条约束），够用 |
| 大模型密钥 | 可选 |

## Windows

本版在 Windows 11、64 位 Python 3.12.4 的独立虚拟环境中，通过了环境自检和无密钥演示的接口验证，包括审批、96 个时段回放及两份 Word 下载。平台运行不需要安装训练框架。测试集在该环境中 63 项通过，3 项原库对照按 Windows 规则跳过。

先把压缩包完整解压到本机可写目录，例如 `C:\Projects\industrial-ems`。如果是从另一台电脑复制项目，只取源代码和项目自带的资源，重新创建本机环境，不要复制 `.venv`、`runtime` 和 `local_env.bat`。

1. 从 [python.org](https://www.python.org/downloads/) 安装 Python，安装时勾选 “Add python.exe to PATH”。
2. 双击 `scripts\windows\install.bat`，只做一次，需要联网。程序装在项目自己的 `.venv` 里，不影响其他 Python 环境。
3. 双击 `verify.bat`，看到“环境正常”即可。未设置大模型密钥只会提示，不影响手动演示。可选运行 `test.bat` 核对示例，Windows 会跳过三项原库对照。
4. 双击 `start.bat`，浏览器会自动打开。如果网页没有打开，请访问启动窗口显示的 `http://127.0.0.1:端口`。使用期间保留窗口，结束时按 Ctrl+C。

Python 不在 PATH 里的话，在同一文件夹新建 `local_env.bat`，写一行 `set "PYTHON=你的python.exe完整路径"`。这个文件不会进入 git。

如果脚本找不到 Python，先在命令提示符中检查 `python --version` 或 `py -3.12 --version`。要手动安装，在包含 `pyproject.toml` 的目录中使用 PowerShell，无需修改执行策略。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,pdf]"
.\.venv\Scripts\python.exe -m industrial_ems doctor
.\.venv\Scripts\python.exe -m industrial_ems serve
```

## Linux 和 macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
industrial-ems doctor
industrial-ems serve
```

只有重新训练模型才需要 PyTorch。没有 NVIDIA 显卡时，先装 CPU 版，省几个 GB：

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[train]"
```

## 安装选项

| 命令 | 用途 |
|---|---|
| `pip install -e .` | 运行平台 |
| `pip install -e ".[pdf]"` | 另外支持往知识库导入 pdf |
| `pip install -e ".[train]"` | 重新生成数据、训练模型 |
| `pip install -e ".[dev]"` | 运行测试 |

## 第一次使用

1. 打开平台后，铃铛会提示收到一份需求响应邀约，点“前往查看”。
2. 核对并登记邀约。没有大模型密钥时，手动填写：2026-09-24，14:00—16:00，100—200 kW，4 元/kWh。
3. 到“运行监视”看看设备状态，可以选一种模拟情景，看数据异常时生产确认会怎样变化。
4. 点页面标题旁的蓝色按钮推进时间。每到需要人处理的步骤，时间会停下来等。
5. 进入 9 月 24 日后，在“日内滚动优化”和“运行偏差分析”页签分别点自己的开始按钮，结果会从空白逐步画出来，可以暂停、调速度。
6. 一路办到 9 月 25 日核算，再到“报告中心”下载 Word。

右下角“重新演示”可以换三份邀约：常规、补偿标准未写明、响应功率超出园区能力。

## 大模型密钥

在页面右下角“设置”里填写，或设置环境变量 `DEEPSEEK_API_KEY`。页面里填的密钥保存在用户目录的 `.industrial_ems/deepseek.key`，不在项目文件夹里。启动时会使用环境变量或此前保存的明文密钥。使用大模型功能可能产生费用，邀约、生产说明、运行数据、提问和检索到的资料会发送给 DeepSeek。演示时只使用示例数据。详见[安全说明](../SECURITY.md)。

## 环境变量

| 变量 | 作用 |
|---|---|
| `DEEPSEEK_API_KEY` | 大模型密钥 |
| `INDUSTRIAL_EMS_HOME` | 运行时文件的位置，默认是项目下的 `runtime/` |
| `INDUSTRIAL_EMS_CONFIG` | 园区配置文件，默认是包内的示例园区 |
