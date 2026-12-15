# PROGRESS — Project.GT2

## 当前阶段

首版公开资料调研完成，等待机主执行实机确认清单阶段 A + B（只读/不开机）。

## 已完成

- [x] 仓库骨架与 UltraCode 规范接入（`.agents/`、`AGENTS.md`、`CLAUDE.md`/`GEMINI.md` 软链）
- [x] 双许可：代码 MIT（`LICENSE`），文档 CC BY-SA 4.0（`LICENSE-CC-BY-SA-4.0.txt`）
- [x] 公开仓库创建并推送：https://github.com/PlutoKeating/Project.GT2
- [x] `.gitignore` 设置本地私有资料（`local/`）、密钥与固件 dump 过滤
- [x] 三路公开资料调研：`notes/hardware.md`（55 URL）、`notes/hacking.md`（88 来源）、`notes/ecosystem.md`（102 来源）
- [x] 交叉核验并修正：GT2 传输层为经典蓝牙 BR/EDR（RFCOMM），FE86 BLE GATT 属 GT1/手环路径
- [x] `reports/2026-12-15-首版调研报告.md` 与 `docs/00-机主实机确认清单.md`
- [x] 更新 `docs/README.md`、根 `README.md` 与 `reports/README.md`

## 下一步

1. 机主按 `docs/00-机主实机确认清单.md` 回报阶段 A + B（不升级、不重置、不公开 SN/MAC）。
2. 根据回报回填 `notes/hardware.md` / `notes/ecosystem.md`，写 `docs/01-hardware/` 与 `docs/02-software/` 初稿。
3. 建立 `data/firmware/versions.md` 与资源索引（只记录元数据与哈希）。
4. 实现离线工具：`.hwt` 检查器（HWHD02、头/FAT 自洽）与 `.bin.apk` 头/组件表解析（独立实现 + 最小样例测试）。
5. 协议/表盘/Gadgetbridge 实验与拆机均需在动手前再次确认。

## 待清理

- 误创建的 private 空仓库（另一账号名下）待机主在 GitHub 设置中删除，或为该账号的 gh token 开启 `delete_repo` 后清理。
