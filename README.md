# Industrial EMS · 工业园区能量管理平台

园区收到一份邀约，要求明天 14:00 至 16:00 削减负荷。哪些设备能少用电，能少用多少？如果 15:00 后生产线必须满负荷运行，还值得参与吗？

用这个本地仿真平台，你可以查看光伏与负荷预测，比较两种生产安排下的储能和设备调度方案，回放一天的执行过程，最后导出 Word 决策单和核算单。

**首次体验只需要 64 位 Python 和浏览器。** 项目自带合成数据、训练好的模型参数和示例邀约。普通 CPU 即可运行，无需 GPU、Node.js、单独的数据库服务或大模型密钥。首次安装需要联网下载 Python 依赖。

[安装说明](docs/installation.md) · [常见问题](docs/faq.md) · [复现实验](docs/reproduction.md) · [系统架构](docs/architecture.md) · [数据来源](docs/data.md) · [English](#english)

![示例园区总览，展示光伏出力、负荷、购电曲线及储能能量流向](docs/images/overview.png)

## 在自己的电脑上启动

### Windows

1. 安装 [Python 3.12 或 3.13](https://www.python.org/downloads/windows/) 的 64 位版本，安装时勾选 **Add python.exe to PATH**。
2. 把项目完整解压到路径较短的可写文件夹。打开包含 `README.md` 和 `pyproject.toml` 的目录，再进入 `scripts\windows`。不要直接在压缩包里运行。
3. 按下表双击脚本。安装和自检结束后，按任意键关闭对应窗口。

| 顺序 | 脚本 | 怎样确认成功 |
|---|---|---|
| 1 | `install.bat` | 显示 `Done`。首次使用或更换电脑时运行 |
| 2 | `verify.bat` | 显示「环境正常」。密钥未设置只是提示 |
| 3 | `start.bat` | 浏览器打开「示例园区微电网能量管理平台」 |

以后直接运行 `start.bat`。使用期间保留启动窗口，结束时在窗口按 **Ctrl+C**。浏览器没有自动打开时，请复制窗口打印的网址，通常是 [http://127.0.0.1:8765](http://127.0.0.1:8765)。端口被占用时程序会自动换到下一个空闲端口。

### Linux / macOS

在项目根目录打开终端，确认 `python3 --version` 为 3.12 或 3.13，再执行以下命令。macOS 未实测。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
industrial-ems doctor
industrial-ems serve
```

下次打开终端，进入同一目录，重新激活环境后运行 `industrial-ems serve`。如需手动指定端口，可用 `industrial-ems serve --port 9000 --no-browser`。

## 跑通第一份邀约

首次建议选择**常规邀约、无生产限制**，保持「运行监视」里的模拟情景为「正常」。页面显示的是模拟时间，遇到需要人工处理的步骤会暂停。

1. **登记邀约。** 点击右上角铃铛的「前往查看」，进入「需求响应工作台」。未配置 DeepSeek 时，按邀约原文填写下表六项，点击「确认，登记邀约」。
2. **确认生产安排。** 用页面上方蓝色按钮推进时间。在「生产确认」选择「无生产限制」，核对并确认两个时段的可削减功率。
3. **审批。** 查看「方案对比」，进入「应邀审批」，选择「同意参与，提交反馈」。继续推进至 9 月 24 日。
4. **回放执行。** 打开「优化调度」，在「日内滚动优化」点「开始滚动优化」，再到「运行偏差分析」点「开始偏差分析」。两页各自播放，都是 96 个 15 分钟时段。
5. **核算和下载。** 推进到 9 月 25 日，在工作台点「确认核算结果」。进入「报告中心」，选择本次记录，分别下载应邀决策单和响应核算单。

| 响应日 | 开始 | 结束 | 功率下限（kW） | 功率上限（kW） | 补偿单价（元/kWh） |
|---|---|---|---:|---:|---:|
| 2026-09-24 | 14:00 | 16:00 | 100 | 200 | 4 |

默认方案的预计收益约为 **1469.3 元**，执行后约为 **1476.8 元**。点击右下角「重新演示」，在生产确认单上将 15:00 至 16:00 的「生产允许上限」填为 0（或点「不响应」），可以看到只有第一个小时参与响应。

| 2026-09-24 模拟结果 | 无生产限制 | 15:00 后不能削减 |
|---|---:|---:|
| 14:00 至 15:00 可削减功率（kW） | 157.66 | 157.66 |
| 15:00 至 16:00 可削减功率（kW） | 156.19 | 0 |
| 日前预计收益（元） | 1469.3 | 731.1 |
| 执行后收益（元） | 1476.8 | 740.7 |
| 执行后减排（kg CO₂） | 144.2 | 76.8 |

在默认场景下，当天运行费用从不参与时的 26882.1 元降至 26660.8 元（按一位小数展示）。费用未扣除响应补偿，收益包含节约的费用和响应补偿。

| 生产限制下的审批 | 96 步滚动调度 |
|---|---|
| ![工作台显示第二个小时无法响应](docs/images/workflow.png) | ![日内滚动优化及求解状态](docs/images/dispatch.png) |

<details>
<summary>查看运行监视、设备调度、源荷预测和报告中心截图</summary>

| 运行监视 | 动辅设备调度 |
|---|---|
| ![设备通信和数据质量](docs/images/monitor.png) | ![制冷、空压、水泵和照明的削减与补用电](docs/images/devices.png) |
| ![光伏预测与模拟出力](docs/images/forecast.png) | ![应邀决策单预览](docs/images/report.png) |

</details>

## 功能和做法

| 功能 | 做法 |
|---|---|
| 源荷预测 | 光伏日前 CNN-LSTM、日内 LightGBM；负荷日前、日内 XGBoost |
| 优化调度 | 日前优化加 96 次日内滚动优化，混合整数线性规划，用 Gurobi 求解；光伏、储能和动力辅助设备一起安排 |
| 运行监视 | 通信状态、数据质量、分项负荷和用能自平衡，可模拟电表掉线等故障；数据异常的设备参与响应前要人工核实 |
| 需求响应 | 邀约登记、生产确认、方案对比、审批、执行、核算，用 LangGraph 实现，可中断后接着办 |
| 智能体和问答 | 三个智能体提取信息、解释结果；能源助手从 10 个查询工具取数；政策查询附原文和页码 |

大语言模型只读写文字。预测、优化、约束校验和核算都由程序完成，是否参与由人决定。

## 已知限制

- 光伏、负荷、气象和监视信号都是合成或模拟的，没有接入真实设备。
- 制冷、空压、水泵、照明的可削减比例和补用电系数是设定值，没有经过现场试验。
- 进入 9 月 24 日时，程序一次算完全天 96 次滚动优化，页面按模拟时间逐步展示。每次优化只使用当时已发布的预测。
- 需求响应流程固定在 2026 年 9 月 24 日这一天，日期不能在页面上更改。
- 当前知识库上的政策问答试验还没有运行，见[对比试验](docs/experiments.md)。

## 数据、密钥和分享

- **演示范围**　光伏、气象、负荷均由[生成程序](training/generate_data.py)合成。算例固定在 2026 年 9 月 24 日，不控制真实设备。政策文件仅供检索演示，使用前请核对有效版本。
- **无密钥模式**　未设置 `DEEPSEEK_API_KEY` 且本机没有已保存密钥时，可手动填写邀约和生产限制，完成预测、调度、审批、核算与报告导出。政策查询只显示原文，AI 能源助手不可用。
- **可选联网功能**　在「设置」填入 DeepSeek 密钥或设置上述环境变量。调用可能产生费用，相关文字、运行数据和检索到的文档片段会发送给服务商。导入的自有文件也可能被检索，请勿输入或导入敏感材料。
- **本地存储**　页面保存的密钥以明文存放在用户目录的 `.industrial_ems/deepseek.key`。默认的 `runtime/` 包含本机数据库、报告、导入文件和完整调用记录。分享时只发送干净源码包，排除 `runtime/`、`.venv/`、`scripts/windows/local_env.bat` 和个人配置。
- **访问方式**　服务只监听本机地址，未设置登录权限。其他人应在自己的电脑上安装运行。详见[安全说明](SECURITY.md)。

## 命令行与验证

以下命令在项目根目录、已激活的虚拟环境中执行。Windows 用户可在 PowerShell 里将 `industrial-ems` 替换为 `.\.venv\Scripts\python.exe -m industrial_ems`，无需激活环境。

```bash
industrial-ems forecast 2026-09-24
industrial-ems forecast "2026-09-24 14:00"
industrial-ems dispatch
industrial-ems dispatch --limit 15=0
industrial-ems kb list
```

前两条命令分别输出目标日的 24 点预测、从 14:00 起报的未来 4 小时预测。两条调度命令分别复现上表的两种方案。默认算例使用 `gurobipy` 随包提供的限规模许可。

Windows 可双击 `scripts\windows\test.bat` 运行自动化测试。其他系统在已激活的环境中执行以下命令。

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

平台直接读取模型参数，只有重新训练和原库对照测试才需要 PyTorch、LightGBM、XGBoost。本版使用 Windows 11 和 Python 3.12.4 验证，63 项通过，三个原库对照测试按 Windows 规则跳过。训练会更新模型和数据，建议在独立副本按[复现指南](docs/reproduction.md)执行。

## 模型与工程文档

在 55 天合成测试集上，预测误差如下。合成负荷较规律，误差不能直接用于估算真实园区的预测精度。

| 任务 | 方法 | RMSE（kW） | 简单对照 RMSE（kW） |
|---|---|---:|---:|
| 光伏日前 | CNN-LSTM | 384.24 | 948.85 |
| 光伏日内 16 步 | LightGBM | 279.48 | 1050.99 |
| 负荷日前 | XGBoost | 82.98 | 1577.01 |
| 负荷日内 16 步 | XGBoost | 69.3 | 409.17 |

| 想了解的内容 | 入口 |
|---|---|
| 数据生成、预测和调度模型 | [合成数据](docs/data.md) · [预测指标](docs/models.md) · [优化约束与结算](docs/optimization.md) |
| 设备与运行情景 | [园区配置](src/industrial_ems/config/example_park.toml) · [运行监视](docs/monitoring.md) |
| 智能体、政策问答与试验限制 | [智能体](docs/agents.md) · [知识库](docs/rag.md) · [对比试验](docs/experiments.md) |
| 源代码与开发 | [分层架构](docs/architecture.md) · [主包](src/industrial_ems/) · [测试](tests/) · [参与开发](CONTRIBUTING.md) |

## 许可与引用

原创代码、合成数据和训练得到的模型权重使用 [MIT 许可证](LICENSE)。第三方组件、政策文件和大模型输出的来源及使用条件见[第三方声明](THIRD_PARTY_NOTICES.md)。

**本项目的平台框架和演示系统已用于学术论文研究。如有借鉴，请注明来源**，引用格式见 [CITATION.cff](CITATION.cff)。

## English

Industrial EMS simulates demand response at an industrial park with solar generation, battery storage and flexible equipment. Compare two production schedules, replay 96 quarter-hour dispatch decisions and export the decision and settlement reports. The interface and reports are in Chinese. All operational data are synthetic.

Use 64-bit Python 3.12 or 3.13. Extract the project, open a terminal in the folder containing `pyproject.toml`, create and activate a virtual environment, then run `python -m pip install -e .`, `industrial-ems doctor` and `industrial-ems serve`. On Windows, run `install.bat`, `verify.bat` and `start.bat` under `scripts\windows`. A DeepSeek key is optional. The local server normally opens at `http://127.0.0.1:8765`. Use the address printed in the terminal if the port changes.

The platform framework and demo have been used in academic research. If you build on this project, please credit the source (see [CITATION.cff](CITATION.cff)).
