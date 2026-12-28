# 参与开发

```bash
pip install -e ".[dev]"
git switch -c feature/xxx
# 修改之后
python -m pyflakes src tests experiments
pytest
```

全部通过后发起 Pull Request。

## 代码约定

- 新代码放在哪一层，看 [docs/architecture.md](docs/architecture.md)。下层不能引用上层，测试会检查。
- 文件和目录用英文名；业务概念的函数、变量沿用中文，和页面用词一致。前端按中文字段名读取接口数据，改名时要一起改。
- 园区参数写进 `config/`，不要写死在代码里；不要使用绝对路径。
- 改动调度模型、预测代码或数据后，如果算例数字变化，请在说明里写清原因，再更新 `tests/acceptance/reference.json`，并同步 README 和文档里的数字（测试会检查 README）。

## 不要提交

- 密钥、`.env`、Gurobi 许可证。
- `runtime/` 里的数据库、调用记录和报告。
- 真实园区的数据，包括缩放、加噪或拟合后的数据。
- 没有再分发权的文件，例如技术标准原文。新增第三方内容要同时写进 `THIRD_PARTY_NOTICES.md`。

## 版本管理

- `main` 保持随时可用，改动走分支。
- 提交说明用前缀：`feat` 新功能、`fix` 修复、`docs` 文档、`test` 测试、`refactor` 重构、`data` 数据或模型。
- 版本号写在 `src/industrial_ems/__init__.py`，按[语义化版本](https://semver.org/lang/zh-CN/)递增。发布时更新 `CHANGELOG.md` 和 `CITATION.cff`，再打标签。

## 较大的文件

目前单个文件都小于 3 MB，直接放在 git 里。今后模型或数据超过 50 MB 时，用 GitHub Releases 或独立的数据仓库发布，在代码里校验文件摘要，不要直接提交。
