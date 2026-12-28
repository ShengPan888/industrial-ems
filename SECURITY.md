# 安全说明

## 适用范围

本项目是科研仿真与决策支持软件，**不要用于控制真实设备或接入生产环境**。平台没有登录和权限控制，只监听本机地址 127.0.0.1，请不要改成对外开放。

## 数据去向

- 首次安装需联网下载依赖。运行前若已设置 `DEEPSEEK_API_KEY` 或在本机保存过密钥，大模型功能会自动使用它。两者均不存在时可手动演示，不会请求 DeepSeek。
- 使用大模型时，邀约原文、生产说明、提问，以及回答所需的园区数据和政策片段会发送给 DeepSeek。请不要输入敏感信息。
- 密钥保存在用户目录的 `.industrial_ems/deepseek.key`（明文，仅本人可读，Windows 上依赖系统的用户目录权限），或由环境变量提供，不写入日志。
- 大模型调用的完整内容记在本机 `runtime/llm_calls.jsonl`，不需要时可以删除。

## 给其他人发文件

请从已审核的 Git 提交导出源码包，例如在仓库根目录执行 `git archive --format=zip --prefix=industrial-ems/ -o ../industrial-ems-source.zip HEAD`。先确认要分发的改动已经提交。不要直接打包整个工作目录。`.gitignore` 对普通压缩软件无效。保留本机 `runtime/`、`.venv/`、`scripts/windows/local_env.bat` 和密钥文件，不随源码包发送。`experiments/results/` 下的示例结果受 Git 跟踪，若重新运行过付费试验请先检查差异。

## 报告安全问题

请使用 GitHub 仓库 Security 页面的 “Report a vulnerability” 私下报告，不要直接开公开 Issue。报告里请不要包含真实的密钥或数据。

## 支持的版本

只维护最新版本。
