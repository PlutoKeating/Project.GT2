# 01 硬件资源

目标设备：HUAWEI WATCH GT 2 46mm，型号 **LTN-B19**（本机蓝牙名 `HUAWEI WATCH GT 2-70C`，`70C` 为本机 MAC 末 3 位十六进制，已确认）。

- 来源：公开资料见 `notes/hardware.md`、`notes/hacking.md`、`notes/ecosystem.md`；机主实机确认见 `data/device-verification.md`；首版汇总见 `reports/2026-12-15-首版调研报告.md`。
- 拆机操作见 [teardown.md](teardown.md)。

## 已确认 / 强证据

| 项目 | 结论 | 置信度 |
|---|---|---|
| 型号与尺寸 | LTN-B19 = Watch GT 2 46mm；45.9 × 45.9 × 10.7 mm，约 41 g（不含表带）；22 mm 表带 | 官方 + 机主确认 |
| 本机蓝牙名后缀 | `70C` = 本机 MAC 末 3 位十六进制；项目名 `GT2-70C` 指此机 | 机主确认 |
| 屏幕 | 1.39" AMOLED 圆形 454×454 | 官方 |
| 内存 / 存储 | 32 MB RAM + 4 GB ROM | 官方 |
| 电池 / 充电 | 455 mAh；2 针磁吸顶针，5V，≤2 小时；无无线充电 | 官方 + 机主外观确认 |
| 传感器 | 加速度、陀螺仪、地磁/罗盘、光学心率（含 SpO2）、环境光、气压、电容佩戴检测 | 官方 |
| 连接 | BT 5.1（BR/EDR + BLE）；无 Wi-Fi、无蜂窝/eSIM；46mm 有麦克风与扬声器 | 官方 |
| NFC | 中国版 46mm 有；本机系统无入口，**推测定为无 NFC 变体**（需拆机确认硬件） | 官方 + 机主观察 |
| 防护 | 5ATM（ISO 22810:2010） | 官方 |
| 系统 | Huawei LiteOS（非 Android / Wear OS） | 多家评测 + 官方口径 |
| 主控架构 | STM32L4R9 + HiSilicon Hi1132（麒麟 A1）双芯；LTN-B19 精确料号待拆机确认 | 42mm / GT2 Pro 拆解交叉证据 |
| 无线数据链路 | 经典蓝牙 BR/EDR（RFCOMM + SDP），LPv2 协议；不走 BLE GATT | Gadgetbridge 源码 + 维护者说明 |

## 待拆机确认

- LTN-B19 主板完整 BOM 与丝印：是否确为 `Hi1132GFCV110` + `STM32L4R9ZI`；RAM / Flash(eMMC) / PMIC / GNSS / NFC / 音频 / IMU / 罗盘型号。
- 电池丝印与额定容量（公开资料有 `HB472023ECW` 与 455/215 mAh 商家冲突）。
- NFC 硬件是否存在（本机无软件入口）。
- 测试点 / 调试接口（UART / JTAG / SWD / SPI）与 STM32 RDP 状态；无公开参考，先只读拍照，不盲探。
- 屏蔽罩下芯片与 GNSS 芯片（Sony CXD5605 / S4LP173 候选）。

## 风险提示

- 拆机会破坏 5ATM 防水与保修；屏幕为胶粘，分离风险最高；电池与心率板为焊盘焊接。
- 机主已于 2026-12-15 授权在非主力设备上拆机与二次开发，仅用于非商用/非售卖研究；执行时仍按 `teardown.md` 的拍照与停止点控制风险。
