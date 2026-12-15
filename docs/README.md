# Handbook

华为 Watch GT2-70C（LTN-B19，Watch GT 2 46mm）破解与二次开发手册。当前状态：公开资料首版调研与机主只读确认完成，进入拆机取证与离线解析工具阶段。

## 先读这些

- [硬件资源](01-hardware/README.md)：已确认规格、双芯架构、待拆机确认项。
- [第一阶段拆机取证指南](01-hardware/teardown.md)：当前机主行动入口（开后盖 + 取双主板拍照，不拆屏幕/屏蔽罩）。
- [机主实机确认记录](../data/device-verification.md)：2026-12-15 确认结果与授权范围。
- [首版调研报告](../reports/2026-12-15-首版调研报告.md)：结论、冲突裁决、路线优先级与红线。
- [工具说明](04-tools/README.md)：只读 `.hwt` 检查器与候选固件 `.bin.apk` 探针；另有 [`.hwt` 格式核对](../reports/2026-12-15-hwt格式核对与检查器.md) 与 [固件候选包离线分析](../reports/2026-12-15-固件候选包离线分析.md)。
- 原始调研笔记：[硬件](../notes/hardware.md) · [破解方案与固件](../notes/hacking.md) · [协议与工具链](../notes/ecosystem.md)。
- 历史清单（归档）：[机主实机确认清单（已执行）](00-机主实机确认清单.md)。

## 章节状态

| 章节 | 内容 | 状态 |
|---|---|---|
| `01-hardware/` | 芯片、存储、传感器、调试接口、电源与外壳；拆机指南 | 公开资料 + 机主只读确认；BOM 待阶段 2 拆机照片 |
| `02-software/` | 固件结构、系统组件、LPv2 协议、配套 App、表盘格式 | 公开资料已调研；依赖手机 App 的步骤暂缓 |
| `03-hacking/` | 社区破解路线、风险分级、回退与禁止事项 | 已梳理，待实机结果补全 |
| `04-tools/` | 工具与脚本使用说明 | 已交付 `hwt_inspect.py` 与 `fw_probe.py`，59 项 unittest 通过 |
| `05-resources/` | 固件、资料、社区链接索引 | 链接见 `notes/` 参考来源与 `data/firmware/` |

## 当前结论（2026-12-15）

- 型号 `LTN-B19` = HUAWEI WATCH GT 2 46mm；本机蓝牙名后缀 `70C` 来自 MAC 末 3 位十六进制，故项目名 `GT2-70C`，不是独立型号。
- 硬件为 STM32L4R9 + HiSilicon Hi1132（麒麟 A1）双芯（LTN-B19 精确 BOM 待拆机确认）；LiteOS；经典蓝牙 BR/EDR（RFCOMM）走 LPv2，不走 BLE GATT。
- 本机系统无 NFC 入口，推测无 NFC；无 Wi-Fi / 蜂窝；2 针磁吸充电。
- 无公开 root / 自定义固件 / 刷机 / 救砖路径；可复现路线集中在 `.hwt` 表盘、Gadgetbridge、离线包分析与官方受限的 Lite Wearable JS 应用（API 5）。
- 机主已授权在非主力设备上拆机与二次开发，仅用于非商用/非售卖纯实验研究。
