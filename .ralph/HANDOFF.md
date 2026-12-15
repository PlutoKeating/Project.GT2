# HANDOFF — Project.GT2

## 仓库状态

- 仓库：`PlutoKeating/Project.GT2`（工作目录为仓库根）
- 远端：`git@github.com:PlutoKeating/Project.GT2.git`（public，main）
- 阶段：首版调研完成，等待机主实机只读确认（`docs/00-机主实机确认清单.md` 阶段 A + B）

## 关键约束

- 公开仓库：所有提交必须脱敏，设备唯一标识、账号、密钥、未清洗日志只放本地 `local/`（gitignore）。
- 不提交华为专有固件或官方/第三方表盘原文件，只记录来源、版本、SHA256、获取方式。
- 硬件操作由机主本人执行；拆机、切 Gadgetbridge（可能恢复出厂）、固件下载/修改、调试口探测前需再次确认。
- GT2（LTN-B19）传输层为经典蓝牙 BR/EDR（RFCOMM），不是 BLE GATT；FE86/FE01/FE02 属 GT1/手环 BLE 路径。

## 关键文档

- `docs/00-机主实机确认清单.md`：机主当前行动入口
- `reports/2026-12-15-首版调研报告.md`：首版结论、冲突裁决与路线优先级
- `notes/hardware.md`、`notes/hacking.md`、`notes/ecosystem.md`：带引用的完整调研笔记

## 下一步

1. 等机主回报阶段 A + B；把结果回填 `notes/` 与 `docs/`。
2. 之后做 `data/firmware/versions.md`、handbook 第 1–2 章、离线 `.hwt` / `.bin.apk` 解析工具。
3. 对公开固件候选保持低可信度；不得作为刷机依据。

## 已知问题

- 清理误创建的 private 空仓库（另一账号名下），由机主在 GitHub 设置中删除。
- 本地 `gh` 默认 token 与目标账号不一致；以 `PlutoKeating` 身份调用 API 时显式用 `GH_TOKEN=$(gh auth token -u PlutoKeating)`。
- 机主若回报 `GT2-70C` 后缀与 MAC 后三位关系，需要同步修订 README/报告措辞。
