# 各部分的来源与许可

仓库里不同内容的许可不同。[LICENSE](LICENSE) 中的 MIT 许可证只适用于下表“原创”部分。

## 仓库内包含的内容

| 内容 | 来源 | 许可 | 是否修改 |
|---|---|---|---|
| 源代码（`src/`、`training/`、`tests/`、`experiments/`、`scripts/`，下列第三方内容除外） | 原创，Pan Sheng | MIT | — |
| 合成的光伏、负荷、气象数据 | 原创，由 `training/generate_data.py` 生成 | MIT | — |
| 预测模型权重 | 原创，用上述合成数据训练 | MIT | — |
| 试验样本、模拟邀约 | 原创 | MIT | — |
| 大模型试验的原始返回 `experiments/results/llm_responses.jsonl` | 由 DeepSeek 接口生成，输入为模拟文字 | 供复现研究使用，另受 [DeepSeek 用户协议](https://www.deepseek.com/)约束 | 未修改返回内容，判分字段由程序生成 |
| 园区示意图 `web/park.png` | 由 AI 工具生成，不对应真实园区 | 随仓库提供。AI 生成图片的著作权归属在各地规定不一 | — |
| Apache ECharts 6.1.0 `web/echarts.min.js` | Apache 软件基金会，<https://echarts.apache.org/> | [Apache-2.0 全文](licenses/ECharts-LICENSE.txt) 和 [上游 NOTICE](licenses/ECharts-NOTICE.txt) | 否 |
| Lucide 图标（`web/app.js` 中的 SVG 路径） | Lucide Contributors，<https://lucide.dev/> | [ISC](https://lucide.dev/license) | 只选用部分图标 |
| 政策文件片段 `integration/rag/knowledge/chunks.jsonl` | 见下表 | 不适用 MIT，见下文 | 节选并切分 |

页面使用系统自带字体，仓库不包含字体文件。

### Lucide 许可声明

> ISC License. Copyright (c) for portions of Lucide are held by Cole Bemis 2013-2022 as part of Feather (MIT). All other copyright (c) for Lucide are held by Lucide Contributors 2022.
> Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted, provided that the above copyright notice and this permission notice appear in all copies.
> THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

### 政策文件

| 文件 | 发文机关 | 文号 | 官方来源 |
|---|---|---|---|
| 福建省发展和改革委员会关于印发《福建省电力需求响应实施方案》的通知 | 福建省发展和改革委员会 | 闽发改规〔2024〕14号 | [链接](http://fgw.fujian.gov.cn/zfxxgkzl/zfxxgkml/bwgfxwj/202407/t20240723_6487310.htm) |
| 需求响应竞价流程 | 福建省发展和改革委员会 | 闽发改规〔2024〕14号 | [链接](http://fgw.fujian.gov.cn/zfxxgkzl/zfxxgkml/bwgfxwj/202407/t20240723_6487310.htm)，上述通知的附件1 |
| 需求响应邀约流程 | 福建省发展和改革委员会 | 闽发改规〔2024〕14号 | [链接](http://fgw.fujian.gov.cn/zfxxgkzl/zfxxgkml/bwgfxwj/202407/t20240723_6487310.htm)，上述通知的附件2 |
| 需求响应基线计算方法 | 福建省发展和改革委员会 | 闽发改规〔2024〕14号 | [链接](http://fgw.fujian.gov.cn/zfxxgkzl/zfxxgkml/bwgfxwj/202407/t20240723_6487310.htm)，上述通知的附件3 |
| 福建省发展和改革委员会关于印发福建省电力负荷管理实施细则的通知 | 福建省发展和改革委员会 | 闽发改规〔2024〕10号 | [链接](http://fgw.fujian.gov.cn/zfxxgkzl/zfxxgkml/bwgfxwj/202405/t20240513_6447953.htm) |
| 工业绿色微电网建设与应用指南（2026—2030 年） | 工业和信息化部办公厅等五部门 | 工信厅联节〔2025〕77号 | [链接](https://www.miit.gov.cn/)，链接为发文机关网站首页，可按文号检索 |
| 工业企业和园区数字化能碳管理中心建设指南 | 工业和信息化部办公厅 | 工信厅节〔2025〕13号 | [链接](https://www.gov.cn/zhengce/zhengceku/202503/content_7014249.htm) |
| 零碳园区建设基本条件 | 国家发展改革委、工业和信息化部、国家能源局 | 发改环资〔2025〕910号 | [链接](https://www.ndrc.gov.cn/xxgk/zcfb/tz/202507/t20250708_1399055.html)，《关于开展零碳园区建设的通知》附件1；日期为网站发布日期 |
| 国家级零碳园区建设指标体系（试行） | 国家发展改革委、工业和信息化部、国家能源局 | 发改环资〔2025〕910号 | [链接](https://www.ndrc.gov.cn/xxgk/zcfb/tz/202507/t20250708_1399055.html)，《关于开展零碳园区建设的通知》附件3；日期为网站发布日期 |
| 零碳园区碳排放核算方法（试行） | 国家发展改革委、工业和信息化部、国家能源局 | 发改环资〔2025〕910号 | [链接](https://www.ndrc.gov.cn/xxgk/zcfb/tz/202507/t20250708_1399055.html)，《关于开展零碳园区建设的通知》附件4；日期为网站发布日期 |
| 国家发展改革委 国家能源局关于新形势下配电网高质量发展的指导意见 | 国家发展改革委、国家能源局 | 发改能源〔2024〕187号 | [链接](https://www.gov.cn/zhengce/zhengceku/202403/content_6935790.htm) |
| 国家发展改革委 国家能源局关于促进电网高质量发展的指导意见 | 国家发展改革委、国家能源局 | 发改能源〔2025〕1710号 | [链接](https://www.gov.cn/zhengce/zhengceku/202512/content_7053533.htm) |

收录依据：《中华人民共和国著作权法》第五条规定，国家机关的决议、决定、命令和其他具有立法、行政、司法性质的文件不适用该法。这是项目维护者的理解，不是法律意见。片段为节选，以官方原文为准，不得用来表示发文机关认可本项目。

### 没有收录的内容

- 技术标准原文：GB/T 36274-2018、GB/Z 120.305-2026。推荐性标准和标准化指导性技术文件可能受著作权保护，请从[国家标准全文公开系统](https://openstd.samr.gov.cn/)等合法渠道获取后自行导入。
- 任何实测的光伏、负荷和气象数据。

## 引用的公开数值

| 数值 | 来源 |
|---|---|
| 电力碳排放因子 0.5366 kg CO₂/kWh | 生态环境部、国家统计局[《关于发布2022年电力二氧化碳排放因子的公告》](https://www.mee.gov.cn/xxgk2018/xxgk/xxgk01/202412/t20241226_1099413.html) |
| 2026 年节假日安排 | 国务院办公厅公布的放假安排 |

## 通过 pip 安装的依赖

不包含在仓库里，安装时从 PyPI 下载，各自遵循自己的许可证。

| 依赖 | 许可证 | 用途 |
|---|---|---|
| gurobipy | **商业软件**，[Gurobi 许可协议](https://www.gurobi.com/) | 求解。自带限规模许可，超出规模或商业使用需要另行取得许可 |
| torch（训练时） | BSD-3-Clause 等多种许可 | 训练光伏日前模型 |
| lightgbm（训练时） | MIT | 训练光伏日内模型 |
| xgboost（训练时） | Apache-2.0 | 训练负荷模型 |
| numpy、pandas | BSD-3-Clause 等 | 数据处理 |
| fastapi、langgraph、langgraph-checkpoint-sqlite、python-docx、jieba | MIT | 网页、工作流、报告、分词 |
| uvicorn、httpx | BSD-3-Clause | 网页服务、网络请求 |
| pvlib、h5py、scikit-learn（训练时） | BSD-3-Clause | 太阳位置、光伏建模 |
| pypdf（可选） | BSD-3-Clause | 导入 pdf |
| pytest、pyflakes（MIT），scipy（BSD-3-Clause），fpdf2（LGPL-3.0） | — | 仅测试使用 |

DeepSeek 接口是第三方在线服务，使用时遵守其服务条款。
