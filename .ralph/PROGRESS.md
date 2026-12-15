# PROGRESS — Project.GT2

## 当前阶段

机主确认与授权已记录；离线工具与固件候选包取证已交付；等待机主执行拆机取证阶段 1 + 2（照片放 `local/teardown/`）。

## 已完成

- [x] 仓库骨架与 UltraCode 规范接入（`.agents/`、`AGENTS.md`、`CLAUDE.md`/`GEMINI.md` 软链）
- [x] 双许可：代码 MIT（`LICENSE`），文档 CC BY-SA 4.0（`LICENSE-CC-BY-SA-4.0.txt`）
- [x] 公开仓库：https://github.com/PlutoKeating/Project.GT2（public，main）
- [x] `.gitignore` 过滤 `local/`、密钥、固件 dump、`__pycache__/`、`*.pyc`
- [x] 三路公开资料调研：`notes/hardware.md`（55 URL）、`notes/hacking.md`（88 来源）、`notes/ecosystem.md`（102 来源）
- [x] 交叉核验修正：GT2 传输层为经典蓝牙 BR/EDR（RFCOMM），FE86 BLE GATT 属 GT1/手环路径
- [x] `reports/2026-12-15-首版调研报告.md`、`docs/00-机主实机确认清单.md`
- [x] 机主实机确认（2026-12-15）：型号 `LTN-B19`、外观/配件确认；MAC 末 3 位十六进制 `70C` 证实 “GT2-70C” 为蓝牙名后缀；系统无 NFC 入口（推测无 NFC）；其他功能默认正常；手机端 App 已卸载（固件/App 版本未记录）
- [x] 机主授权（2026-12-15）：非主力设备，接受数据丢失风险；授权拆机与二次开发；仅非商用/非售卖纯实验研究
- [x] 新章节：`docs/01-hardware/README.md`、`docs/01-hardware/teardown.md`、`docs/02-software/README.md`、`docs/03-hacking/README.md`、`docs/04-tools/README.md`
- [x] `data/device-verification.md`、`data/firmware/versions.md`
- [x] 工具：`scripts/hwt_inspect.py`（38 unittest）、`scripts/fw_probe.py`（21 unittest），共 59 项通过；独立审查提出的畸形 ZIP 名/解压炸弹/大间隙等 major 已修复并补回归测试
- [x] 报告：`reports/2026-12-15-hwt格式核对与检查器.md`、`reports/2026-12-15-固件候选包离线分析.md`
- [x] 候选包 `1.0.13.20` 本地离线取证（仅存 `local/firmware/...`，不入库）：MD5 与 filelist 一致；SHA256 `6d1638ab...`；30 项组件表；载荷起点 `0x656`；全载荷熵 6.0369；尾部 256B 未确认

## 等待机主

- [ ] 按 `docs/01-hardware/teardown.md` 执行阶段 1 + 2：开后盖、取子板/主板、拍照（不拆屏幕、不拆屏蔽罩、不焊/不加电测试焊盘），照片放 `local/teardown/`，回报完成到哪一步与异常。

## 下一步

1. 收到拆机照片后：核对 BOM/芯片丝印、电池料号容量、NFC 硬件有无；回填 `docs/01-hardware/README.md`、`notes/hardware.md`、`data/device-verification.md`；脱敏后把选图放入 docs。
2. 评估是否需要阶段 3（拆屏蔽罩 / 测试点 / 近看芯片丝印），需先看阶段 2 照片。
3. 机主决定是否重装手机端 App；决定后再恢复协议抓包 / 自制 `.hwt` 测试（先解决 `.hwt` 官方样本 HWHD02 复核）。
4. 继续分析候选包组件表语义/摘要算法/载荷结构（只离线）；不刷机、不上传固件本体。
5. 每次提交前跑 `python3 -m unittest discover -s tests -v` 与链接/脱敏检查。

## 待清理

- 误创建的 private 空仓库（另一账号名下）待机主在 GitHub 设置中删除，或为该账号 gh token 开启 `delete_repo` 后清理。
- 本地 `gh` 默认 token 与目标账号不一致；以 `PlutoKeating` 操作时显式用 `GH_TOKEN=$(gh auth token -u PlutoKeating)`。
