# 02 软件与协议

本章是华为 Watch GT 2 46mm（LTN-B19）的软件、协议与固件手册入口。完整引用与调研过程见 `notes/ecosystem.md`、`notes/hacking.md`，本页只放当前结论与确定性边界。

## 平台

- 系统：Huawei **LiteOS**（非 Android / Wear OS）。开源仅覆盖 LiteOS 内核（`LiteOS/LiteOS`、`kernel_liteos_m`），不含 GT2 的 BSP、GUI、表盘运行时；华为未提供 GT2 原生应用 SDK。
- 硬件双芯（强证据，LTN-B19 精确 BOM 待拆机确认）：`STM32L4R9`（Cortex-M4 应用 MCU） + `HiSilicon Hi1132`（麒麟 A1，蓝牙/音频）。
- 官方开发入口：表盘设计工具 Theme Studio / hwtTool；以及受限的 Lite Wearable JS 应用（HAP）：GT2 属 API 5，仅 JS，依赖 HarmonyOS NEXT 之前的华为手机 + 运动健康 + 应用调测助手 + AGC 调试 Profile/UDID/手动签名，且 GT2 46mm 应用市场能力仅见中国大陆版固件 `11.2.15.10` 起。属于高门槛探索路线，非主路线。

## 通信协议

- 传输层（已确认）：GT2 走**经典蓝牙 BR/EDR（RFCOMM）**，SDP 服务线索 `82FF3820-8411-400C-B85A-55BDB32CF060`（待我们实机复核）；**不走 BLE GATT**。
- 应用层：华为私有 **LPv2**，帧格式 `0x5A + 长度 + 类型 + 服务/命令 + TLV + CRC16`（CRC-CCITT/XMODEM），支持分片；握手顺序 `1/1 LinkParams → 1/19 Auth → 1/15 BondParams → 1/14 Bond`，之后业务命令按需 AES-128-CBC/GCM 加密；Gadgetbridge 另有 HiChain / HiChain Lite / normal 分支，GT2 当前固件走哪条未验证。
- 历史资料中 `FE86/FE01/FE02` GATT 服务属于 GT1/手环的 BLE 路径，不适用于 GT2。
- 开源参考：Gadgetbridge（GT2 标记 Mostly supported）、`zyv/huawei-lpv2`（帧/TLV/握手文档，BLE 手环为主）、`01luyicheng/huawei-gt2`（Linux RFCOMM 客户端，自述未真机验证）。
- 当前限制：机主已卸载手机端 App，依赖华为运动健康 / Gadgetbridge 的抓包与配对实验暂缓；当前固件版本与 App 版本未记录。

## 表盘 `.hwt`

- 容器：ZIP；核心条目 `com.huawei.watchface`、`description.xml`、`preview/cover.jpg` 等。
- `description.xml` 的 `<screen>` 为屏幕代号；42mm/GT2e 为 `HWHD01`，**46mm 预期 `HWHD02`，尚无本机官方样本核实**。
- `com.huawei.watchface`：16 字节小端头（`version, xmllen, maplen, binlen, reserved`）+ protobuf 布局 + FAT（每项 `<u32 offset, u32 size>`）+ 8 字节标记 + 图片数据（BGRA RLE / RGB565 等）。
- 工具：本仓库只读检查器 `scripts/hwt_inspect.py`（见 `docs/04-tools/` 或脚本 `--help`）；社区工具 `hwt-gt2e`、`404foundOwO/huawei-watchface-editor` 等可参考，但均缺 LTN-B19 46mm 实机验证。
- 风险：错误/超大/模板不匹配表盘可致黑屏、冻结、触摸或蓝牙异常；恢复靠强制重启或恢复出厂，不保证成功。

## 固件

- OTA 包：外层 ZIP（`filelist.xml` + `changelog.xml`）+ 载荷 `Latona_mcu_bt_dsp_app_<ver>.bin.apk`。
- `.bin.apk` 不是 ZIP/APK，含代号 `Latona`、版本、构建日期与多组件表（MCU/BT/DSP/APP 等）及压缩载荷；签名/安全启动校验无公开信息，默认按“已签名/受保护”处理。
- 公开候选包 `1.0.13.20`（`cnoim/ltn_b19_1_0_13_20`，来源可信度低，仓库描述写 LTN-B29 与组件名 LTN-B19 不符）只做离线研究，绝不作为刷机依据；哈希与元数据见 `data/firmware/versions.md`，解析报告见 `reports/2026-12-15-固件候选包离线分析.md`。
- 官方升级不支持版本回退；无公开 PC 刷机工具、fastboot/ADB 入口、分区表或救砖包。

## 待确认

- 当前固件版本（未记录）；本机 `.hwt` 的 screen 代号；当前固件是否接受平文自制表盘与 LPv2 握手/加密分支；安全启动与调试口保护状态（拆机后只读确认）。
