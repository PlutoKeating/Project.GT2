# HANDOFF — Project.GT2

## 仓库状态

- 仓库：`PlutoKeating/Project.GT2`（public，main）；工作目录为仓库根
- 阶段：首版调研 + 机主只读确认 + 离线工具已交付；等待机主执行拆机阶段 1 + 2
- 测试：`python3 -m unittest discover -s tests -v`（59 项通过）

## 关键约束

- 公开仓库：所有提交必须脱敏，设备唯一标识、账号、密钥、未清洗日志只放本地 `local/`（gitignore）。
- 不提交华为专有固件或官方/第三方表盘原文件；只记录来源、版本、SHA256、获取方式。候选包仅存 `local/firmware/ltn_b19_1_0_13_20/`。
- 仅用于非商用、非售卖纯实验研究；机主已授权在非主力设备上拆机与二次开发（接受数据丢失风险）。
- 红线：不刷写修改固件、不解锁 STM32 RDP、不写选项字节、不用第三方线刷/救砖包、不装改版华为运动健康 APK；拆机不拆屏幕/不拆屏蔽罩/不对未知焊盘加电（当前阶段）。
- GT2（LTN-B19）传输层为经典蓝牙 BR/EDR（RFCOMM），不是 BLE GATT；FE86/FE01/FE02 属 GT1/手环 BLE 路径。

## 关键文档

- `data/device-verification.md`：机主确认记录与授权范围
- `docs/01-hardware/README.md` 与 `docs/01-hardware/teardown.md`：硬件章节与当前拆机取证指南
- `docs/02-software/README.md`、`docs/03-hacking/README.md`、`docs/04-tools/README.md`：手册各章入口
- `reports/2026-12-15-首版调研报告.md`、`reports/2026-12-15-hwt格式核对与检查器.md`、`reports/2026-12-15-固件候选包离线分析.md`
- `notes/hardware.md`、`notes/hacking.md`、`notes/ecosystem.md`：带引用的完整调研笔记
- `data/firmware/versions.md`：候选包版本与哈希元数据

## 本机私有资料（不入库）

- `local/firmware/ltn_b19_1_0_13_20/`：`filelist.xml`、`changelog.xml`、`Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk`（180,205,441 B；MD5 与 filelist 一致；SHA256 `6d1638ab3900af2a294bffd5d3527893ac933c74bc844b2b371d6b26a3c23090`）
- `local/teardown/`：待机主放入拆机原始照片

## 下一步

1. 等机主按 `docs/01-hardware/teardown.md` 完成阶段 1 + 2，把原始照片放 `local/teardown/` 并回报步骤完成情况；不要主动拆屏幕/屏蔽罩或焊盘加电。
2. 收到照片后：查看/放大丝印，确认 BOM、电池型号与容量、NFC 硬件；更新 `docs/01-hardware/README.md` / `notes/hardware.md` / `data/device-verification.md`；选图脱敏后再入库。
3. 机主已卸载手机端 App，手机 App 相关（抓包、Gadgetbridge、`.hwt` 官方样本）暂缓，等机主决定是否重装。
4. 候选包离线分析可继续（组件标签语义、摘要算法、私有压缩/加密），严禁刷机或上传固件本体。

## 已知问题

- 清理误创建的 private 空仓库（另一账号名下），由机主在 GitHub 设置中删除。
- 本地 `gh` 默认 token 与目标账号不一致；以 `PlutoKeating` 调用 API 时显式用 `GH_TOKEN=$(gh auth token -u PlutoKeating)`。
- 本机当前固件版本、App 版本、`.hwt` 屏幕代号、安全启动/RDP 状态等仍未确认（见 `docs/02-software/README.md` 待确认）。
