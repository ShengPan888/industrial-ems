# 架构

## 分层

由下往上排列，每一层只能引用它下面的层。`tests/test_architecture.py` 读取每个文件的 import 来检查。

| 层 | 负责 | 可以引用 |
|---|---|---|
| `core` | 数据契约、园区配置、抽象接口、异常 | 无 |
| `domains` | 预测诊断、柔性评估、调度数学模型、监视信号的诊断和统计。不读文件、不联网、不直接引用 gurobipy | core |
| `validation` | 独立检查邀约参数、大模型输出、优化结果 | core、domains |
| `evidence` | 指标注册表、数据指纹、大模型调用记录 | core、domains |
| `integration` | 数据文件、预测模型、求解器、大模型、检索、数据库、文件存储 | core、domains、evidence |
| `inference` | 预测服务、调度服务、三个智能体 | 以上各层 |
| `reporting` | 生成 Word | core、integration |
| `assembly` | 工作流、助手、网页、命令行 | 全部 |

`config/example_park.toml` 是园区配置，`core/project/settings.py` 负责读取。

## 几条边界

| 边界 | 怎么做到 |
|---|---|
| 算法与页面分离 | 页面只调用 `assembly/platform/api.py`，不含计算；命令行可以不经网页直接算 |
| 训练与使用分离 | 训练用 PyTorch、LightGBM、XGBoost；平台只读参数文件，用 numpy 计算（`integration/models/trees.py`、`pv/network.py`），`tests/test_model_equivalence.py` 检查与原库一致 |
| 预测模型与业务分离 | 业务只依赖 `core/ports.py` 的 `预测模型` 接口 |
| 数学模型与求解器分离 | `domains/dispatch` 只写变量、约束、目标，`integration/solver` 负责创建、求解、取值 |
| 大模型与数值计算分离 | 大模型只读写文字，见 [agents.md](agents.md) |
| 数据、配置、代码、结果分离 | 分别在 `assets/`、`config/`、源码、`runtime/` |

## 怎样避免旧数据

平台用模拟时间推进。时间走到哪里，`assembly/dr_workflow/ledger.py` 就把 8 张业务表写到哪里，还没发生的数据不在表里。每次读取前核对时间、流程内容和行数，不一致就重写。模型或数据文件换过之后（`evidence/fingerprint.py`），旧的办理不能继续，需要重新演示。

## 怎样扩展

| 想做的事 | 改哪里 |
|---|---|
| 换园区参数、电价 | 复制 `config/example_park.toml` 修改，设置环境变量 `INDUSTRIAL_EMS_CONFIG`。改光伏容量后要重新生成数据并训练 |
| 换数据 | 按 [data.md](data.md) 的格式替换 `training/data/`，再运行训练和 `training/build_assets.py` |
| 换预测模型 | 在 `integration/models/` 新增实现，满足 `预测模型` 接口，再在 `inference/forecasting.py` 换上 |
| 换动辅设备的能力 | 改配置文件的 `动辅设备`；增减设备时，分项负荷数据要有同名的列 |
| 接真实信号 | 替换 `integration/datasource/telemetry.py`，见 [monitoring.md](monitoring.md) |
| 换求解器 | 在 `integration/solver/` 换实现。建模函数用的是 Gurobi 的 Model 接口，要提供同样的方法 |
| 换大模型 | 在 `integration/llm/` 新增实现，提供 `问()` |
| 加约束或变量 | `domains/dispatch/` |
| 加报告 | `reporting/` 写内容，`assembly/report_center/` 登记 |
| 加助手工具 | `assembly/energy_assistant/tools.py`，新指标登记在 `evidence/metrics_registry.py` |

## 目录和依赖关系

```mermaid
flowchart TB
    A["assembly 应用编排：工作流 · 助手 · 网页 · 命令行"]
    R["reporting 报告输出"]
    F["inference 预测服务 · 调度服务 · 三个智能体"]
    G["integration 预测模型 · Gurobi · 大模型 · 检索 · 数据库"]
    V["validation 独立校验"]
    E["evidence 证据与追溯"]
    D["domains 领域算法与数学模型"]
    C["core 数据契约 · 配置 · 接口"]
    A --> R & F
    F --> G & V
    R --> G
    G --> E & D
    V --> D
    E --> C
    D --> C
```

上层可以引用下层，反过来不行，`tests/test_architecture.py` 会自动检查。

```text
industrial-ems/
├── src/industrial_ems/
│   ├── config/            园区配置（设备、电价、需求响应、日历）
│   ├── core/              数据契约、项目配置、抽象接口、异常
│   ├── domains/           预测诊断、柔性评估、调度数学模型
│   ├── validation/        邀约、大模型输出、优化结果的独立检查
│   ├── evidence/          指标注册表、数据指纹、调用记录
│   ├── integration/       数据源、预测模型、求解器、大模型、检索、数据库、文件
│   ├── inference/         预测服务、调度服务、智能体
│   ├── reporting/         Word 报告
│   └── assembly/          需求响应工作流、能源助手、网页平台、报告中心、命令行
├── training/              合成数据生成、四个模型的训练和评价
├── experiments/           大模型对比试验
├── tests/                 自动化测试
├── docs/                  文档
└── scripts/windows/       双击运行的脚本
```

### 需求响应怎么走

```mermaid
flowchart LR
    A[邀约原文] --> B[需求响应智能体<br/>提取要点] --> C[程序逐项<br/>核对原文] --> D{{负责人登记}}
    D --> E[次日预测<br/>可削减功率] --> F[负荷智能体<br/>读生产说明] --> G{{生产主管确认}}
    G --> H[日前优化] --> I{{负责人审批}}
    I --> J[96 次滚动优化] --> K[事后核算] --> L{{负责人确认}} --> M[核算单]
```

六边形是必须由人处理的步骤。
