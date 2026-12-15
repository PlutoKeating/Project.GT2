# HANDOFF — Project.GT2

## 仓库状态

- 本地路径：`/home/pluto/Project.GT2`
- 远端：`git@github.com:PlutoKeating/Project.GT2.git`（public，main）
- 最新提交：`初始化项目骨架并接入规范`

## 关键约束

- 公开仓库：所有提交必须脱敏，设备唯一标识、账号、密钥、未清洗日志只放本地 `local/`（gitignore）。
- 不提交华为专有固件原文件，只记录来源、版本、SHA256、获取方式。
- 硬件操作由机主本人执行。

## 下一步

1. 收集三个调研 subagent 的笔记（`notes/hardware.md`、`notes/hacking.md`、`notes/ecosystem.md`）。
2. 交叉核验关键事实（型号 LTN-B19、GT2-70C 变体、芯片、固件格式、社区工具可用性）。
3. 产出 `reports/` 首版调研报告与 `docs/` handbook 初稿，并给机主一份实机确认清单。

## 已知问题

- 清理误创建的 private 空仓库（另一账号名下），由机主在 GitHub 设置中删除。
- 本地 `gh` 默认 token 与目标账号不一致；以 `PlutoKeating` 身份调用 API 时显式指定账号 token。
