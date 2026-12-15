# 华为 Watch GT2（LTN-B19）软件生态、通信协议、固件工具链与跨领域方法调研

> 调研日期：2026-12-15
> 范围：华为 Watch GT2 46 mm（LTN-B19，代号 Latona）的软件平台、蓝牙通信协议（经典蓝牙 BR/EDR + LPv2）、表盘格式、固件分析工具链、跨领域方法与项目定位。
> 方法：公开网页、开源仓库、开发者文档与公开逆向资料桌面调研；未下载固件、未连接或操作实机、未登录站点、未使用任何账号或凭据。
> 证据标记：**[已确认]** = 官方文档或源代码/公开元数据直接支持；**[强证据]** = 多条公开资料一致或第三方实机报告，但未在本项目复现；**[假设]** = 工程推断，禁止作为刷机/改机前提；**[未知]** = 无可靠公开信息。
> 注意：本笔记中的 `.bin.apk` 结构与表盘二进制字段来自对公开源码/研究文档的整理，**未由本项目重新下载大文件验证**；凡未在 LTN-B19 上实机确认的条目均单独标注。
>
> **2026-12-15 晚更新**：机主确认型号 LTN-B19、外观/配件与 MAC 末 3 位 `70C` 后缀，系统无 NFC 入口（推测无 NFC），手机端 App 已卸载、固件/App 版本未记录；已授权非商用纯研究拆机与二次开发。公开候选包已在本地 `local/` 做离线取证（见 `reports/2026-12-15-固件候选包离线分析.md`），仍不入库、不刷机。详见 `data/device-verification.md`。

---

## 0. 结论速览

| 主题 | 目前能确认的结论 | 对项目的直接影响 |
|---|---|---|
| 软件平台 | 运行华为 LiteOS（非 Android/Wear OS）；GT2 系列硬件是双芯片方案，公开拆解显示 **STM32L4R9（Cortex-M4） + 海思 Hi1132（Kirin A1，蓝牙/音频等）**，不能理解为单一 Kirin A1 跑全部软件；GT2 专用 SDK/应用部署路径不存在，官方仅提供表盘工具（Theme Studio/hwtTool）[R2][R7][R8][R20] | 固件分析与调试需同时考虑 Cortex-M4（STM32L4R9）和 Kirin A1；不能照搬手机 SoC 的破解经验 |
| 通信协议 | 华为私有协议 **LPv2**：`0x5A + 长度 + 类型 + 服务/命令 + TLV + CRC16`，握手含链路参数、挑战应答认证、绑定参数、绑定；之后 AES-128-CBC/GCM 加密。**GT2（LTN-B19）走经典蓝牙 BR/EDR（RFCOMM + SDP 服务），不走 BLE GATT**；FE86 服务 + FE01/FE02 特征属于 GT1/手环的 BLE 路径 [R99][R100][R101][R102]。Gadgetbridge 已支持 GT2 大部分功能 [R36][R42][R43] | 不需要重写协议栈；以 Gadgetbridge 为参考实现，但抓包与传输分析要抓经典蓝牙（BP/EDR RFCOMM），不能只抓 BLE GATT |
| 表盘 | `.hwt` 为 ZIP，核心是 `com.huawei.watchface`（16 字节头 + protobuf 布局 + FAT + 8 字节标记 + BGRA/RGB565 图片数据）；GT2 42 mm 对应 HWHD01、46 mm 对应 HWHD02；GT2e 上已有社区工具和实机验证，GT2 46 mm 仍缺专门验证 [R61][R62][R63][R64] | 可直接复用现有工具与格式研究，重点补 GT2 46 mm 的兼容矩阵与校验器 |
| 固件包 | GT2 固件是 `filelist.xml` + `.bin.apk`（例如 `Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk`，180,205,441 字节），内含 `Latona` 代号、版本、组件表与压缩载荷；华为 Health 通过 hicloud/GRS 检查更新。没有公开的 GT2 刷机/提取工具 [R25][R52][R53][R56] | 固件包只读解析、版本/哈希编目是可落地的增量工作；严禁把固件本体提交进仓库 |
| 安全 | GT2 的启动签名/安全启动、调试口保护状态、`.bin.apk` 验签算法均无公开确认；STM32L4R9 具备 RDP/WRP/PCROP 与系统 bootloader，但不能据此判断实机配置。交叉验证建议按“默认已签名/受保护”处理 [R13][R14][R22][R55][R58] | 先无创观察与只读解析；硬件操作只对备用机、先备份、后最小化实验 |
| 工具链 | 静态：binwalk/unblob、Ghidra/IDA、radare2、Python 结构化解析；动态/硬件：SWD/JTAG（OpenOCD、J-Link/ST-Link/CMSIS-DAP/Black Magic Probe）、UART、逻辑分析仪、eMMC/Flash 读取；可参考 Garmin、COROS PACE 3、PineTime 的公开研究流程 [R80][R82][R83][R87][R88][R94] | 先做 `.bin.apk` 与 `.hwt` 的离线解析，再考虑需要拆机的调试路径 |

---

## 1. 软件平台、SoC 与启动/安全

### 1.1 设备定位与硬件架构

- **产品与型号**：HUAWEI WATCH GT 2 发布于 2019-09；46 mm 版本型号 **LTN-B19**，42 mm 版本型号 **DAN-B19**；GT 2 Pro 为 VID-B19 等衍生型号。本仓库目标 LTN-B19 为 46 mm，1.39 英寸 454×454 AMOLED，官方参数 4 GB 存储、32 MB RAM；42 mm 为 1.2 英寸 390×390，RAM 16 MB [R1][R3][R10]。
- **营销层面 SoC**：华为称 GT2 搭载自研 **Kirin A1** 可穿戴芯片，双芯片设计，Cortex-M7 应用处理器（最高 200 MHz，10 µA/MHz）、蓝牙 5.1/BLE 5.1 双模、支持音频，芯片尺寸约 4.3 × 4.4 mm，集成蓝牙处理单元、音频处理单元、超低功耗应用处理器和独立 PMU [R3][R5][R8][R9]。Notebookcheck 的评测也将其 CPU 记为 Kirin A1（Hi 1132），并提到约 356 MHz 音频处理器 [R4]。
- **拆解揭示的实际双芯结构（强证据，但注意型号）**：
  - TechInsights 对 **Watch GT 2 DAN-B19（42 mm）** 的拆解摘要写明：基于 **STMicroelectronics STM32L4R9ZI** 微控制器与 **HiSilicon Hi1132GFCV110 Bluetooth 5.1 SoC** [R7]。
  - eWiseTech 对 **Watch GT 2 Pro** 的拆解列出主板主要 IC：**HiSilicon Hi1132（Kirin A1 蓝牙 5.1 芯片）**、**STMicroelectronics STM32L4R9（ARM Cortex-M4 微控制器）**、AP Memory RAM 芯片、MXIC Flash、ST54H NFC、AK09918 电子罗盘；背面为 Toshiba THGBMNG5D1LBAIK 4 GB eMMC、Sony GNSS、X-Powers AC107 音频 ADC [R8]。
  - **推断与边界**：GT2 系列很可能是 **STM32L4R9 作为主控/图形与应用 MCU，Hi1132 承担蓝牙/音频（及其应用核）** 的双芯架构。STM32L4R9 系列具备 Cortex-M4F、最多 2 MB Flash、640 KB SRAM、LCD-TFT/DSI、Chrom-ART/Chrom-GRC 圆形显示优化等特性，适合承担表盘与图形显示 [R11][R12]。但**LTN-B19（46 mm）的精确 BOM 目前没有找到可直接引用的公开拆解**，上述为 DAN-B19 与 GT2 Pro 的交叉证据，属于 **[强证据/待确认]**。不要把 GT1 的 STM32L4R9 + SPI NAND 或手机 SoC 经验直接套到 LTN-B19。
- **调试含义**：如果 LTN-B19 与公开拆解同构，则可能存在两条不同的固件/调试对象：STM32L4R9（Cortex-M4，ST 体系，标准 SWD/系统 bootloader 文档完善）与 Hi1132（蓝牙 SoC，公开调试资料几乎为零）。固件包名 `Latona_mcu_bt_dsp_app_*` 同时包含 `mcu`、`bt`、`dsp`、`app` 字样，也与双芯/多组件结构一致 [R52][R56]。

### 1.2 操作系统：LiteOS 及其开源边界

- 多家发布/评测与社区资料确认 GT2 运行 **Huawei LiteOS**（华为自研实时操作系统，非 Android/Wear OS）[R2][R6][R5]。
- **LiteOS 开源情况**：
  - 华为 LiteOS 内核在 GitHub `LiteOS/LiteOS`（BSD-3-Clause）与 Gitee `LiteOS/LiteOS` 开源，支持 ARM Cortex-M0/M3/M4/M7 与 Cortex-A，提供任务/内存/中断管理、低功耗 Tickless、串口 Shell 等组件 [R16][R17]。
  - OpenHarmony 的轻量内核 **LiteOS-M** 由 LiteOS 内核演进而来，支持 RISC-V 与 Cortex-M3/M4/M7/M33；OpenHarmony 文档与 `openharmony/kernel_liteos_m` 仓库可查 [R18][R19]。
  - 维基百科将 Huawei LiteOS 标为已停止维护（discontinued）[R21]，但这不等于 GT2 设备端没有继续维护的私有分支。
- **开源范围仅限内核，不包括手表系统**：
  - 没有公开的 GT2 BSP、GUI 框架、系统服务、表盘渲染器源码或固件构建方式；LiteOS 仓库不等于手表固件。
  - LiteOS 仓库 issue #630（2018-12 提问“Watch GT 的 LiteOS 和 SDK 是否对开发者开放”）长期无官方答复，社区结论是：LiteOS 内核开源与手表应用部署是两件事，华为未提供 GT 系列的第三方应用 SDK；2020 年底出现的 HarmonyOS 可穿戴开发文档针对后续产品，不改变 GT/GT2 的限制 [R20]。
  - 官方给 GT2 开发者的入口是**表盘制作**（Theme Studio / hwtTool 及华为主题设计规范），不提供原生应用开发支持 [R75][R76][R79]。
  - AsteroidOS 社区曾讨论为 Watch GT/GT2 移植 Linux 系系统，讨论结论是这代设备属于 MCU 级硬件、不具备运行 Linux 所需条件，因此不能把 GT2 当作 Android/Linux 手表处理 [R59]。
- **HarmonyOS 命名混淆**：部分媒体在 2022 年称 GT2 运行 HarmonyOS [R28]，但 GT2 早期系统为 LiteOS，华为后续在 Watch 3/GT3 等新品上引入 HarmonyOS/LiteOS-A 与轻量应用框架；GT2 的 11.x 固件虽增加了应用市场能力，但其底层内核版本仍无公开说明。对外表述建议写“**LiteOS 系（华为私有可穿戴系统，后期固件加入应用市场能力）**”，不要断言具体内核版本号。

### 1.3 固件版本线与能力分水岭

公开报道与官方发布说明可见以下版本轨迹（不同地区、42/46 mm、渠道不同步，且存在内测/测试版）：

| 版本 | 时间/渠道 | 主要变化 | 出处 |
|---|---|---|---|
| 1.0.7.16 / 1.0.8.16 | 2020 年前后 | 早期 GT2 固件；SpO2、自动运动识别等 | [R30] |
| 1.0.12.12 / 1.0.13.20 / 1.0.15.10 | 2020–2022 | 1.0.x 序列；1.0.13.20 对应公开完整包 `Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk` | [R3][R52][R53] |
| 11.0.14.90 / 11.0.15.10 | 2021-12 至 2022-03（中国/内测） | 大版本号跨到 11.x，报告称开始支持应用市场/第三方应用 | [R32] |
| 11.2.15.10 | 2022-03（中国大陆） | 42 mm 从 1.2.13.56、46 mm 从 1.2.13.62 升级；新增锁屏密码、预置高德地图、**支持安装第三方应用（应用市场）**、心脏健康研究、生理周期等；仅限中国大陆、Android/EMUI/HarmonyOS 手机；iOS 不支持高德 | [R25][R26][R27][R28] |
| 11.0.16.10 | 2022-08（全球推送） | 约 75.32 MB，系统稳定性；有用户反馈触控问题 | [R29] |

- 华为官方支持页面说明：GT2 升级路径为“运动健康 > 设备 > 固件更新”，或手表端“设置 > 系统菜单 > 软件更新”；系统升级不支持版本回退 [R23][R24]。
- 官方中国区 FAQ 说明“运动健康里找不到应用市场”的三个原因：海外设备、配对 iOS、手表版本低于 11.0.14.xxx [R31]。这说明 **11.x 的应用市场能力有地区/手机/版本限制**，不能把 11.2.15.10 的中国区功能当作全球通用能力。
- **对研究的含义**：协议行为、表盘安装限制、可用服务命令都可能随固件分支（1.0.x / 11.0.x / 11.2.x）与地区变化。任何结论必须绑定“手表固件版本 + 手机 App 版本 + 地区/渠道”。

### 1.4 启动、安全启动与签名机制

- **GT2 专属公开资料缺失**：没有找到华为官方对 GT2 启动链、eFuse/OTP 公钥哈希、镜像签名算法、防回滚机制的白皮书或技术文档。XDA 上关于 Watch GT 系列固件 dump/mod/flashing 的帖子中，2022 年的结论仍是“没有公开的 dump 或修改系统文件的方法” [R58]；opengt 对 GT1（FTN-B19）的缺口分析同样未发现公开可用路径 [R55]。
- **可参考但不能直接移植的证据**：
  - 华为 EMUI 安全白皮书记载了华为手机/平板体系的安全启动：ROM SoC Bootloader 用 eFuse 中的公钥哈希校验 Flash bootloader 公钥，再逐级验签 bootloader、内核等镜像，失败则终止启动 [R22]。这仅作**华为设备体系的安全模型参考**，不能当作 GT2 的可穿戴固件规范，但可作为“默认应假定有安全启动”的依据。
  - STM32L4R9 系列支持读出保护（RDP）、写保护（WRP）、PCROP 等选项字节；RDP Level 1 限制调试/主 Flash 访问，从 Level 1 回到 Level 0 会触发全片擦除，RDP Level 2 会关闭调试/系统 boot 访问且不可逆；芯片还有系统存储区 bootloader（USART/I2C/SPI 等接口）[R13][R14][R15]。**实机 RDP/option byte 状态未知**，不能假设是 Level 0。
  - Hi1132（Kirin A1）的启动与调试保护没有公开文档。
  - Gadgetbridge 的华为 OTA 代码包含按能力协商的“签名长度”处理，并会校验 `filelist.xml` 中的大小/MD5/SHA-256；这说明固件更新链路存在签名/完整性相关字段，但**具体算法、密钥与是否在设备端强制验签仍未知** [R55][R56]。
  - Watchface 侧：GT2 时代的 `.hwt` 可通过 Gadgetbridge 直接上传平文载荷 [R61][R62]；但 2026 年 HarmonyOS 6.1 及以后机型出现“表盘传输完成但不显示”，社区指出新系统需要华为服务器按次签名，Gadgetbridge issue #6199 与 HuaSideload 文档均记录了该现象 [R49][R50]。这属于**新代 HarmonyOS 手表**的限制，GT2 当前 11.x 固件是否引入类似校验尚需实机确认。
  - WristMirror 文档称部分固件的普通下载流程会检查授权、账户/设备绑定与摘要，并给出“替换已有表盘资源槽”的规避路径；同时明确这不等于关闭固件验签或为任意资源生成授权 [R72]。
- **关于漏洞**：华为 PSIRT 的 CVE-2018-7926（手表权限配置不当）影响的是 **Huawei Watch 2**（Android 系），不涉及 GT2，不能作为 GT2 提权或绕过验签的证据 [R60]。
- **结论**：对 GT2 采取 **“默认已签名/受保护，安全启动与调试保护状态未知”** 的工作假设；在拿到完整备份和恢复方案前，不向主用设备写入任何修改后的固件或表盘。

### 1.5 官方开源代码与 SDK 可用性汇总

| 类别 | 可用性 | 说明 |
|---|---|---|
| LiteOS 内核 | 开源（BSD-3-Clause） | GitHub/Gitee `LiteOS/LiteOS`、OpenHarmony `kernel_liteos_m`；仅内核与通用组件，不含手表 GUI/BSP [R16][R18] |
| GT2 原生应用 SDK | 无公开可用 | LiteOS issue #630 无官方支持；官方可穿戴开发/应用市场仅面向后续产品与特定固件/地区 [R20][R25][R31] |
| 表盘设计工具 | 官方免费工具（需注册/设计师认证测试） | Theme Studio/hwtTool 支持 GT 系列表盘制作；测试安装需要具备“主题设计师（表盘）”权限的华为账号 [R75][R77] |
| 表盘格式规范 | 官方只给设计规格与限制，未给二进制格式文档 | 二进制格式由社区逆向（见第 3 节）；官方只公布包大小/图层/预览等验证要求 [R76][R78] |
| 固件/刷机工具 | 无公开官方 PC 刷机工具 | 官方只通过 Huawei Health OTA；无公开 GT2 fastboot/ADB/串口刷机入口 [R23][R58] |
| 手机端协议实现 | 开源社区成熟 | Gadgetbridge（Huawei/Honor 支持，GT2 “Mostly supported”）、zyv/huawei-lpv2（Python，MIT）等 [R36][R41] |

---

## 2. 配套 App 与通信协议

### 2.1 逆向路径与方法论

SBA Research 在 2019 年 easterhegg 的演讲《All Your Fitness Data Belongs to You: Reverse Engineering the Huawei Health Android App》给出了经典流程，适用于 GT/GT2 时代的 Huawei Health（包名 `com.huawei.health`）[R33][R34]：

1. 从 APK 镜像或已安装设备提取 `com.huawei.health` APK（`adb shell pm path` + `adb pull`；或 APKMirror 历史版本）。
2. 用 apktool 解码资源/Manifest，用 jadx/dex2jar/CFR 反编译 DEX；Huawei Health 被 AndResGuard 混淆，资源重打包困难，但 DEX 可分析；应用有启动签名校验，重打包需要处理。
3. 用 `adb logcat` 观察蓝牙日志字符串（该版本释放版本仍保留大量调试日志），配合关键字/交叉引用定位协议处理类（SBA 演讲针对 GT 时代的 BLE GATT 路径；GT2 为经典蓝牙 RFCOMM，见 2.2）。
4. 用 Android HCI snoop（开发者选项中的“蓝牙 HCI 信息收集日志”）获取 `btsnoop_hci.log`，用 Wireshark 分析：GT2 看 BR/EDR 的 SDP + RFCOMM/L2CAP（或直接看 Gadgetbridge 日志），BLE 设备看 ATT/GATT 读写与 `BluetoothGatt` 的 `onServicesDiscovered`。
5. 需要动态跟踪/解密数据库时，用 root + Frida hook `net.sqlcipher.database.SQLiteDatabase` 导出明文数据库（演讲演示用 `ATTACH DATABASE ... KEY ''` + `sqlcipher_export` 解密 `hihealth_003.db`）。

**GT2 时代的演进**：Huawei Health 后续版本加入了 HiChain/HiChain Lite、更新的 OTA 与表盘管理逻辑；opengt 对 Huawei Health 16.1.5.320 的静态分析给出了 2026 年仍可用的 OTA 端点/响应结构线索（见 2.5）[R56]。Gadgetbridge 的 Huawei 实现是当前最完整的开源协议参考 [R35][R36]。

### 2.2 传输层与服务：GT2 走经典蓝牙，FE86 GATT 属 GT1/手环 BLE 路径

**GT2（LTN-B19）传输层（已确认）：**

- Gadgetbridge 维护者在 issue #3890 明确说明 “Huawei Watch GT2 is a bluetooth classic device”，并链接 `HuaweiWatchGT2Coordinator` 源码 [R99]。
- 源码事实：`HuaweiWatchGT2Coordinator extends HuaweiBRCoordinator` [R100]，而 `HuaweiBRCoordinator` 的 `getConnectionType()` 返回 `ConnectionType.BT_CLASSIC`、`getHuaweiType()` 返回 `HuaweiDeviceType.BR`、设备支持类为 `HuaweiBRSupport` [R102]。
- 社区项目 `01luyicheng/huawei-gt2`（自述 2026-11-30 调机后确认、但README 同时写“尚未接入真机”）记录 GT2 经经典蓝牙 RFCOMM 走 LPv2，SDP 服务 UUID `82FF3820-8411-400C-B85A-55BDB32CF060` [R101]。该结论与 Gadgetbridge 源码互相印证，具体 SDP 细节仍待我们实机复核。
- 因此，GT2 的协议抓包应抓 **BR/EDR 的 SDP + RFCOMM**，LPv2 帧与 TLV 编码和 BLE 路径同源（见 2.3），但不能把 BLE 的 ATT MTU、FE86/FE01/FE02 特征直接套到 GT2。

**以下是 GT1/手环（BLE）路径的 GATT 服务，保留作对照与迁移参考，不应当作 GT2 的传输层：**

- **主服务 FE86**（`0000fe86-0000-1000-8000-00805f9b34fb`）：
  - **FE01**（`...fe01...`）：客户端 → 手表，命令/数据写入（write / write-without-response）[R33][R42][R57]。
  - **FE02**（`...fe02...`）：手表 → 客户端，通知（notify；需写 CCCD 开启通知），承载 LPv2 响应/上报 [R33][R57]。
  - **FE03 / FE04**：公开 GT-DEE GATT 记录与 GT1 观察显示 FE03 为可写、FE04 为可通知；Gadgetbridge 与 huawei-lpv2 均未使用它们，用途/帧格式未确认 [R48][R57]。
  - **3802 / 4A02**：另一个厂商服务，GT-DEE 与 GT1 均可见；4A02 属性含 read/write/notify，但 GT1 上读取返回 ATT error 2；用途未知，不要猜测写入 [R48][R57]。
- **标准 Device Information 服务 180A**：可读厂商/型号/固件版本等，但社区观察发现其 revision 值可能很泛（如 1.0.0.1），不能替代从手表 UI 读取的固件版本 [R57]。
- Google 的 `BluetoothGatt` 回调示例明确使用 `0000fe86-...` 服务与 `0000fe01-...`、`0000fe02-...` 特征 [R33]。

### 2.3 Huawei Link Protocol v2（LPv2）线协议

以 `zyv/huawei-lpv2` 的 Wiki、SBA 演讲和 Gadgetbridge 源码为准 [R42][R43][R33]：

**单包、未分片：**

```
0x5A  LLLL  0x00  BODY  CRC16
```

- `0x5A`：魔数。
- `LLLL`：2 字节大端，`len(BODY) + 1`（即把后面的 `0x00` 控制字节也计入）。
- `0x00`：未分片标志。
- `BODY`：`SS CC TLV1 TLV2 ...`，`SS` 为 1 字节 Service ID，`CC` 为 1 字节 Command ID。
- `CRC16`：2 字节大端，CRC-CCITT (XMODEM)，计算范围为从 `0x5A` 到 `BODY` 末尾。

**分片包：**

```
0x5A  LLLL  XX  YY  SLICE-BODY  CRC16
```

- `XX`：分片标志，`0x01` 首片、`0x02` 中间片、`0x03` 末片；`YY`：片序号。
- 拼接所有 `SLICE-BODY` 得到完整 `BODY`；分片场景下仅首片含 Service ID/Command ID。
- 另有“多包（multi package）”模式：把多个单包重新组装；zyv 的实现未支持多包/分片的所有情况（其 Wiki 明确说明当时只实现了单包未分片）[R42]。
- BLE 路径还要考虑 ATT MTU（历史讨论提到 512 字节上限），Gadgetbridge 会在 BLE 层再次分块写入 FE01；GT2 走 BR/EDR RFCOMM，分片遵循 LPv2 分片帧与 RFCOMM 帧长，ATT MTU/FE01 分块不直接适用（GT2 实际分片行为待抓包确认）。

**TLV：**

```
TAG(1B)  LENGTH(varint)  VALUE(LENGTH bytes)
```

- `LENGTH` 使用变长整数（varint，最高位表示是否继续）。
- 若 `TAG` 最高位（MSB）置位，则 `VALUE` 内是嵌套的一个或多个 TLV [R42]。

**典型示例（SBA 演讲中的 Request Link Parameter）：**

```
5A 00 0B 00 01 01 01 00 02 00 03 00 04 00 F1 3B
```

- Service `0x01`、Command `0x01`；TLV 请求：
  - Tag `0x01` 长度 0：请求外设协议版本；
  - Tag `0x02` 长度 0：请求最大帧长；
  - Tag `0x03` 长度 0：请求 `bt_service_mtu`；
  - Tag `0x04` 长度 0：请求 BLE 连接间隔（ms，历史 SBA 抓包中的 BLE 参数；GT2 经典蓝牙链路上的语义需实机确认）[R33]。
- 响应同样为 Service/Command + TLV；SBA 给出的响应包含 Tag `0x01` 协议版本、`0x02` 最大帧长、`0x03` MTU、`0x04` 连接间隔、`0x05` 长度 0x12（18 字节：1 字节 auth version + 16 字节 randA + 1 字节？按演讲字段说明为 auth version 与 randA）[R33]。

### 2.4 握手、认证、绑定与加密

`zyv/huawei-lpv2` 的 Communication Protocol Wiki 与 opengt 的 UUID/协议研究整理出“普通模式”的握手顺序 [R43][R57]：

1. **链路参数协商**：`service_id=1, command_id=1`（LinkParams）——确认协议版本、最大帧长、MTU、连接间隔以及认证版本/随机数。
2. **挑战应答认证**：`service_id=1, command_id=19`（Auth）——客户端发送随机数/挑战，校验设备响应；认证版本由链路参数决定。
3. **绑定参数协商**：`service_id=1, command_id=15`（BondParams）——交换客户端序列号/MAC 等元数据，获取加密计数器。
4. **绑定**：`service_id=1, command_id=14`（Bond）——发送加密的绑定主密钥与 IV（若尚未绑定）。
5. **加密命令交换**：之后业务命令按需加密，部分服务/命令不加密 [R43]。

- **加密算法**：按设备支持 AES-128-CBC（PKCS7 padding）或 AES-128-GCM（无 padding）；存在用于绑定的 master key（用户确认连接时生成/写入）和每次连接生成的 connection key [R43]。
- **通用标签**：Tag `124` 加密标记（已知值 `0x01`）、`125` AES IV、`126` 密文、`127` 确认码（4 字节，如 `00 01 86 A0` = 100000 = OK）[R43]。
- **结果码**：100000 OK、100001 Failure、100002 Request not supported、100003 Permission denied、100004 System busy、100005 Format error、100006 Parameter error、100007 Out of memory、100008 Response timeout、100009 Error [R43]。
- **Gadgetbridge 的实现差异/补充**：
  - 初始链路参数后进入认证设置，可能协商 **HiChain / HiChain Lite / normal** 分支；首次认证需要用户在手表端确认；随后创建/加载每设备 secret key [R57][R36]。
  - HiChain 之后使用 AES-GCM 加密（来自 HuaSideload 对 GT3 SE/OpenHarmony 轻量设备的开发者文档；GT2 是否完全一致未验证）[R51]。
  - 旧 BLE 路径的 Android 层曾标注 `BONDING_STYLE_NONE`；这里的“绑定”指华为协议层的 Bond/BondParams，与系统蓝牙系统层配对是两回事 [R57]。GT2 走经典蓝牙，系统层 Pair/不 Pair 对重连有影响（issue #3890 讨论），具体行为以实机与当前 Gadgetbridge 源码为准 [R99]。
  - 部分固件版本存在“加密不匹配导致无法连接”，Gadgetbridge 文档建议尝试在设备设置中关闭 Encryption；也有用户通过重配/恢复出厂解决 [R36][R39]。
  - **华为账号/ID 与认证**：如果先用官方 Health 配对过，再用 Gadgetbridge 连接可能报 “Authentication key negotiation failed”。可选方案是恢复出厂后重新用 Gadgetbridge 配对，或从官方 App 数据/日志中取得与该账号绑定的认证键（Gadgetbridge 文档描述为 17 位华为账号 ID；**该值属于账号敏感信息，禁止写入本仓库或日志**）[R39]。

**与手机账号的关系**：公开资料显示华为可穿戴的认证键与绑定账号/手表状态相关，恢复出厂或解除配对可能使旧键失效；这与小米/华米生态的 auth key 机制类似（见第 5 节）[R39][R93]。

### 2.5 高层服务、数据同步、表盘与 OTA 传输

**已知服务 ID（zyv Wiki）：**

| Service ID | 名称 | 已知命令示例 |
|---|---|---|
| 1 | DeviceConfig | 1 LinkParams、2 SupportedServices、3 SupportedCommands、4 SetDateFormat、5 SetTime、7 ProductType、8 BatteryLevel、9 ActivateOnRotate、13 FactoryReset、14 Bond、15 BondParams、19 Auth、26 LeftRightWrist、27 NavigateOnRotate、29 RequestDNDStatus 等 [R44] |
| 2 | Notification | 通知/来电等（Wiki 页面未在本次逐条展开）[R41] |
| 7 | Fitness | 2 SetUserInfo、3 GetTodayTotals、21 GetUserInfo、22 TruSleepState、23 HRMonitorState 等（部分标记 permission denied?）[R45] |
| 12 | LocaleConfig | 语言/地区配置 [R41] |

**Gadgetbridge 对 GT2 的支持现状（公开文档）** [R36][R37][R38]：

- GT2 状态为 **Mostly supported**；支持无需官方 App 的初始配对（No-vendor pair）。
- 支持的功能包括：设置、闹钟、通知（部分 bug）、来电接听/拒接（部分机型有 bug）、音乐与音量控制、活动同步、锻炼同步、查找手机（需 Companion Device Pairing）、天气（机型相关）、手机 GPS 发送、**表盘上传**、遥控拍照、部分机型音乐上传、日历/联系人同步、有限的应用安装、**基础固件更新**、部分机型截图、目标设置等。
- 已知问题：
  - 部分固件因加密不匹配无法连接；
  - HarmonyOS 6.1 及以后机型无法安装 `.hwt`（需服务器按次签名），该限制针对新机型，GT2 是否受影响需实机验证 [R49]；
  - 华为手表无 aGPS 更新，首次定位可能很慢；
  - TruSleep 分阶段睡眠（深浅睡）在 HarmonyOS 5 之前的设备未实现，仅同步起止时间；部分机型在关闭 TruSleep 时可用基础睡眠；
  - 同步崩溃后需断开重连，不必删除设备；
  - 多个华为设备同时连接时通知可能不可靠；部分运动类型无法在手表发起。
- **数据同步**：活动/锻炼/睡眠/心率/步数等由华为服务承载；Gadgetbridge 会按设备能力解析；锻炼数据“从上次完整同步点起全部同步”，并支持后续“Reparse the workout data”以重新解析旧数据 [R38]。

**表盘传输路径：**

- **官方路径**：`hwt` 放到手机存储，通过 Huawei Health 的“表盘 > 我的 > 添加表盘”安装；华为官方测试指南要求使用具备设计师权限的华为 ID 登录 Health 才能看到该入口 [R77]；hwt-gt2e README 给出的路径是把 `.hwt` 复制到 `/sdcard/Huawei/Themes/` 后在 Health 中选择 [R61]。
- **Gadgetbridge 路径**：通过 `FileInstallerActivity` 选择 `.hwt`，Gadgetbridge 解析并上传表盘载荷；hwt-gt2e 的 `push` 自动执行 adb 推送并打开安装器；上传完成后在 GB 的 Watchfaces 中选择并设为当前 [R61][R62]。
- **协议细节**：新代固件中可见 `0x27/0x02` 读取表盘列表、`0x28/0x02` 登记文件/申请资源 ID、`0x28` 文件上传（带摘要、分块、终结回执）、`0x27/0x03` 替换已有表盘版本等（WristMirror 文档，针对 GT/FIT/WATCH 等采用兼容协议的手表，未专门标注 GT2 验证）[R72]；HuaSideload 文档（GT3 SE 实测）称表盘只上传 `.hwt` 内的 `watchface.bin` 作为 type 1，应用 type 6、音乐 type 2，文件操作走 `0x28`、应用反馈走 `0x2A/0x02` [R51]。**GT2 的 GT2e/GT2 代际表盘上传很可能使用同一家族的文件传输服务，但具体命令/载荷格式需以 GT2 抓包确认。**

**固件 OTA 路径与协议：**

- 官方路径：Huawei Health 检查更新，经蓝牙把升级包传到手表；官方说明升级期间保持蓝牙连接，失败可重试 [R23]。
- **Huawei Health 侧更新查询（静态分析，GT1 时代研究）**：
  - 默认回退 URL：`https://query.hicloud.com/accessory/v2/checkEx.action`；实际地址由 GRS 远程配置解析；请求 JSON 含 `rules`（DeviceName、deviceId、Language、OS、PackageType）与 `components`（`PackageName=com.huawei.health`、`FirmWare=FW_SCALE/FW_OS` 等）；响应给出组件 `url`、版本、大小等；下载构造为 `<base>full/filelist.xml` 和 `<base>full/<components[0].url>` [R56]。
  - 直接用回退 URL 发请求会对包括 LTN-B19 在内的产品返回固定的 `{"status":"1"}`（看似“无更新”），说明生产地址依赖 GRS 配置或其他会话层，不能靠该回退地址做无登录检查 [R56]。
- **Gadgetbridge OTA 实现（源码事实，来自 opengt 对快照的分析）**：
  - 外层包按 ZIP 解析，根目录 `filelist.xml` 描述组件与文件（`spath`、`dpath`、`operation`、`md5`、`sha256`、`size`、包名/版本字段，新格式还带 `osVersion`）；
  - Gadgetbridge 选择路径以 `.bin.apk` 结尾的载荷，校验大小/MD5/SHA-256；
  - OTA 控制使用华为 service `0x09`，命令包含 start/query、data parameters、chunk request/send、result/error/status、auto-update、new-version notification 等；
  - OTA 管理器读取载荷 offset 4 的小端字段，结合默认/能力上报的 signature length 构造文件标识；部分控制包是否加密在源码注释中仍标为不确定 [R55][R56]。
- **GT2 固件包实例（公开元数据，非本项目下载）**：
  - GitHub `cnoim/ltn_b19_1_0_13_20` 的 release `full` 含 `filelist.xml`、`changelog.xml`、`Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk`（180,205,441 字节）[R52][R53]。
  - 本次只读取了 809 字节的 `filelist.xml` 与 55,642 字节的 `changelog.xml`（未下载 `.bin.apk`）：组件名为 `com.huawei.LTN-B19.firmware`；`changelog.xml` MD5 `D0C22B1578385461F563F0770995F21B`，`Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk` MD5 `34391AFDC64FB19DD1043C7B2C34A3B1`，版本 `1.0.13.20`；changelog 内容为系统稳定性优化。仓库描述写 “LTN-B29”，与组件名 LTN-B19 不一致，使用时需按组件名/版本/地区核实 [R52][R53]。
  - `.bin.apk` 并非 ZIP/APK。opengt 对其前 256 KB 的公开分析称：文件头为 `01 00 88 00 56 06 00 00 01 00 00 00` 等，含 `Latona\0`、`1.0.13.20\0`、构建日期 `2021.08.14 13:08:07`、组件表（u16 id 0x05..0x22、offset/size、16 字节名称如 `B500`、16B+16B 哈希、各组件版本如 `2.0.0.29`、`2.0.0.18`、`2.6.194`、`1.1.20`、`1.0.0.6` 等），其后为压缩载荷；该前缀内未见独立签名块 [R56]。
  - **结论**：GT2 固件是一个包含多组件（MCU/BT/DSP/APP 等）的复合容器；外层 ZIP+manifest 结构已明确，内层组件格式、压缩算法、签名/校验方式尚需离线解析确认。

### 2.6 开源替代客户端与协议库

| 项目 | 语言/平台 | 许可 | 状态（截至 2026-12-15） | 说明 |
|---|---|---|---|---|
| Gadgetbridge | Java/Android | AGPL-3.0 | 活跃；GT2 标注 Mostly supported；持续新增华为设备支持 [R35][R36] | 当前最完整的开源 Huawei/Honor 客户端与协议实现；表盘安装、基础固件更新、活动同步等 |
| `zyv/huawei-lpv2` | Python | MIT | 最后 push 2022-04；49 stars [R41] | 纯 Python LPv2 实现与 Wiki，文档价值高，但只完整支持单包未分片；适合离线解析/学习握手 |
| `psolyca/huawei-lpv2` | Python | MIT | 最后 push 2023-01；3 stars [R46] | zyv 的 fork/补充；同作者 Gist 记录 Honor Band 4 与 LPv2/LPv3 笔记 [R47] |
| opengt（`Sagiroth/opengt`） | Python/脚本 | 未声明 | 最后 push 2026-08；2 stars [R54] | 第一代 Watch GT（FTN-B19）研究；含 LPv2 codec、BLE 只读观察、表盘构造、OTA/固件调研文档，是 GT2 方法论的重要参考，但目标硬件不同 |
| `Escosis/WristMirror` | Android | Apache-2.0（独立实现） | 活跃；93 stars，最近 push 2026-12-13 [R72] | 华为手表表盘管理/安装：直装 + 替换已有表盘槽；支持兼容表盘协议的 WATCH/GT/FIT/BAND，需核对 GT2 兼容性 |
| `burak4arslan/huawei-watch-sideload-ios` | Swift/iOS + 工具 | 见仓库 | 活跃；GT3 SE 实测 [R50][R51] | iOS 端表盘/音乐/应用侧载参考实现；文档记录 HiChain/AES-GCM、0x28 文件上传、0x2A 应用回执等，主要用于新代 OpenHarmony 轻量手表 |
| FreeBuddy（`TheLastGimbus/FreeBuddy`） | Flutter/Dart | Apache-2.0 | 活跃；147 stars [R98] | 华为 FreeBuds 4i 等耳机的开源替代 App；同属华为 LPv2 家族协议（仅设置/控制），可借鉴 APK 逆向与 TLV 处理 |
| `HBtCaptureParser` | — | 见 Codeberg | 在 lpv2 Wiki 的 See also 中列出 [R41] | 抓包解析辅助项目 |

- **建议**：不新写 Android 客户端、不重造 LPv2 编解码库；以 Gadgetbridge 版本快照 + zyv Wiki 为规范来源，必要时向上游提交 GT2 特定修复或测试样本（脱敏）。

### 2.7 已验证 vs 未验证（针对 LTN-B19）

| 条目 | 状态 | 依据/说明 |
|---|---|---|
| GT2 运行 LiteOS、非 Android/Wear OS | **[已确认]** | 多家媒体/评测与官方口径 [R2][R5][R6] |
| GT2 使用 Kirin A1（Hi1132）+ 双芯片架构 | **[强证据]** | 官方营销 + DAN-B19/GT2 Pro 拆解；LTN-B19 精确 BOM 未独立确认 [R7][R8] |
| GT2 传输层为经典蓝牙 BR/EDR（RFCOMM），非 BLE GATT | **[已确认（源码+维护者说明）]** | Gadgetbridge issue #3890 维护者说明 + `HuaweiWatchGT2Coordinator extends HuaweiBRCoordinator`（`ConnectionType.BT_CLASSIC`、`HuaweiBRSupport`）[R99][R100][R102]；RFCOMM/SDP UUID 见社区项目（待实机复核）[R101] |
| GATT FE86/FE01/FE02 用于 LPv2 | **[强证据（GT1/手环 BLE 路径）]** | SBA GT 时代抓包 + Gadgetbridge/lpv2 源码 + GT1 实机观察；**不适用于 GT2 的 BR/EDR 传输** [R33][R57] |
| FE03/FE04/3802/4A02 用途 | **[未知]** | 仅见属性/公开转录；无实现支持，禁止猜测写入 [R48][R57] |
| LPv2 帧格式/CRC/TLV/握手顺序 | **[强证据]** | 多份开源实现与真实抓包示例一致 [R33][R42][R43] |
| GT2 当前固件走普通模式还是 HiChain/HiChain Lite | **[未知/待实机]** | Gadgetbridge 代码支持分支，但不同代际/固件可能不同 [R57][R51] |
| GT2 是否必须关闭/开启加密才能连 Gadgetbridge | **[待实机]** | 文档仅说“部分固件加密不匹配时可尝试关闭 Encryption” [R36] |
| 表盘上传可用、表盘格式一致 | **[强证据/部分待实机]** | GT2e/GT1 实测与社区工具；GT2 46 mm（HWHD02）专门验证缺失 [R61][R62][R72] |
| GT2 官方应用市场可用性 | **[已确认有地区/版本限制]** | 中国区 11.2.15.10 支持；海外/iOS/旧版本不支持 [R25][R31] |
| GT2 固件 OTA 包结构（filelist.xml + .bin.apk） | **[已确认（公开包元数据）]** | cnoim release + opengt 分析 [R52][R56] |
| `.bin.apk` 压缩/签名/组件布局细节 | **[部分未知]** | 仅前 256 KB 公开分析；需离线提取验证 [R56] |
| GT2 安全启动/调试口保护状态 | **[未知]** | 无公开文档；不能以手机/GT1 经验替代 [R55][R58] |
| GT2 可刷入修改后的固件/自由运行应用 | **[无公开证据]** | XDA 线程亦无方法；不等于绝对不可能，但需硬件/漏洞研究 [R58] |
| 新 HarmonyOS 表盘服务器签名 | **[已确认（新机型）]** | GT6/6.1 等机型；GT2 是否适用未知 [R49][R50] |

---

## 3. 表盘（.hwt）格式与工具

### 3.1 `.hwt` 容器结构

**已确认（GT2e/GT2 代际与 Band 8 的社区实测/官方设计资料）：**

- `.hwt` 是 ZIP 压缩包。GT2e/GT2 代际常见条目 [R61][R62]：
  - `com.huawei.watchface`：核心二进制载荷；
  - `description.xml`：标题、作者、屏幕代号（`<screen>HWHD01/HWHD02/...`）、版本等；
  - `preview/cover.jpg`、`preview/aod.jpg`、`preview/icon_small.jpg`：手机端预览图（hwt-gt2e 记录为 960×960/960×960/390×390；不同包可能有差异，需以实际包为准）。
- 较新的 Band/手表包（例如 HWHD07 的 Band 9）还包含 `ability.xml` 与 `hashCode`（四段大写 SHA-256，前三段分别对应 `description.xml`、`com.huawei.watchface`、`ability.xml`，第四段为固定常量）；GT2 代际是否强制要求这两个条目需以实际 GT2 包确认 [R65]。
- 屏幕代号映射（404foundOwO 的整理，并称 GT2 390/454 输出与 Theme Studio 匹配，但未在真机试验）[R64]：
  - **HWHD01**：390×390 圆形，Watch GT 2（42 mm）；
  - **HWHD02**：454×454 圆形，Watch GT 2（46 mm）、GT 2 Pro、GT 2e [R62][R64]；
  - 其他：HWHD06 280×456（Watch Fit/Watch D）、HWHD07 194×368（Band 6–10 等）、HWHD09 466×466（Watch 3/GT3/4，ZIP 内 `watchface.bin` + XML + PNG）、HWHD11 336×480（Watch Fit 2）等。
- 官方 Theme Studio 验证限制（454×454）：资源包 `.bin` 最大 4 MB，`.hwt` 最大 4.5 MB；AOD 像素点亮比例上限 20%（部分设备 10%）[R76][R78]。

### 3.2 `com.huawei.watchface` 二进制布局

综合 `hwt-gt2e`（GT2e 实测，454×454）与 `404foundOwO`、`band9-watchface-generator`（Band 194×368 实测）的文档 [R62][R64][R65]：

**整体：**

```
header (16 B) | protobuf 布局 (xmllen/prolen 字节) | FAT 表 | 8 字节标记 | 图片 body
```

- **Header（16 字节，小端）**：
  - `u16 version`：1 为较老/指针类（analog）表盘，2 为较新/数字类（digital）表盘；
  - `u16 xmllen`（Band 文档称 `prolen`）：protobuf 布局段长度；
  - `u32 maplen`（高 16 位为保留/0，低 16 位等价于 Band 文档的 `fatlen`）：FAT 段字节数（每项 8 字节）；
  - `u32 binlen`（Band 文档称 `bodylen`）：图片区字节数（**包含**后面的 8 字节标记；hwt-gt2e 的表述是“body + 8”）；
  - `u32 reserved/unknown`：观测为 0。
  - 自洽校验：`16 + xmllen + maplen + binlen == len(payload)`（Band 文档给出的形式是 `16 + prolen + fatlen + bodylen == len(payload)`；由于前两个字段在 4 字节对齐上一致，实际可按 16 字节总头验证）。
- **FAT 表**：每项 `<u32 offset, u32 size>`（小端），`offset` 相对 body 起点；资源名按三位数字字符串 `"001"`、`"002"`… 从 1 开始编号（img[0] 对应 `"001"`）。有些表盘存在 `size == 0` 的“哨兵”项，重建时不要移动 [R62][R65]。
- **body 起点**：紧接 FAT 的 8 字节标记（hwt-gt2e 观测常见 `55 55 55 55 55 55 55 55`，但简单模板可能是 `2e 2e 2e 2e 01 00 00 01`；Band 文档观测为 `55 55 55 55 01 00 00 01` 左右的结构）[R62][R64][R65]。**不要靠搜索固定字节定位**，应按 `16 + xmllen + maplen` 计算。
- **图片块**（GT2e/GT2 与 Band 的字段布局略有文档差异，需按实际包解析验证）：
  - hwt-gt2e：每张图以 8 字节头开始：`magic = 45 23 88 88`（小端 0x88882345，表示 BGRA）、`u16 width`、`u16 height`，随后是像素数据 [R62]。
  - 404foundOwO：`u16 0x2345 | u16 format | u16 width | u16 height | words`，`0x8888` = BGRA（straight alpha），`0xF565` = RGB565；与 hwt-gt2e 的 `45 23 88 88` 占 4 字节 magic、随后宽高为 u16 的组合在字节序上是一致的（小端 `0x2345` 写作 `45 23`，`0x8888` 写作 `88 88`），但字段拆分方式应按具体实现测试 [R64]。
  - **像素压缩**：
    - GT2e：BGRA 每像素 4 字节 `[B,G,R,A]`；连续重复像素用 `89 67 45 23`（小端 0x23456789 的字节表示）+ `[B,G,R,A]` + `u32 repeat_count` 表示游程 [R62]。
    - 404foundOwO：按 32-bit word 压缩，`0x23456789, value, count` 表示一个 run（4 个及以上相同 word 才有收益），其余为字面量；RGB565 为 2 字节/像素 [R64]。
    - Band 9 文档：连续 ≥4 个相同像素才写 RLE，否则原样写出；解码必须以 `w*h` 像素为终止条件并校验块结束位置与下一块起点一致 [R65]。
- **protobuf 布局**：
  - 标准 protobuf wire format；顶层含 `Element` 列表（label 0 背景、1 时间、2 日期、3 小组件容器）、表名（英/中）、屏幕代号等 [R64][R65]。
  - 图层绘制类型（不同文档的编号命名略有差异）：GT2e 观测到 type 0 静态图、type 1 旋转指针、type 3 进度/圆弧、type 6 数字序列；404foundOwO 列出 type 0 文本、1 图片、2 按值选图、3 数字切片、6 进度条，另提到指针/圆弧/图表的处理 [R62][R64]。
  - `ambient_mode`：缺省或 0 为普通屏，1 仅 AOD，2 两者都渲染；AOD 像素上限与图层限制见官方验证规则 [R64][R76]。
  - 数值代码（Band 示例，GT2 可能不同）：0 步数、1 卡路里、2 心率、9 电量、17 日期、51 月、52 星期、59–62 时间数字、153/154 分/秒比例等；GT2 表盘应以实际 protobuf 字段和真机探针验证 [R64][R65]。
- **GT2e 上的经验限制（需在 GT2 46 mm 复验）** [R62]：
  - 背景图通过“透明度规则”识别：约 78% 不透明（圆形内接正方形 π/4 ≈ 78.5%）的主背景安全可替换；低于 10% 的 AOD/装饰层不可用大图替换；
  - 图片编码后体积会被加载进 RAM，超过约 690 KB（706,560 字节）可能黑屏/重启；约 334–452 KB 较安全；
  - 模板替换法只适合改背景；数字表盘无全屏背景时可通过在 protobuf 开头插入 type 0 元素并追加图片/FAT 实现“注入背景”；
  - 修改 `xmllen/maplen/binlen` 与 FAT 偏移时必须保持自洽；
  - “Termoe” 模板曾导致手表冻结，原因未知；
  - 真正的 AOD 由固件控制，第三方表盘只能通过 `ambient_mode` 与资源实现“伪 AOD/简化息屏”，不能绕过固件限制。

### 3.3 加密、签名与完整性

- **GT2 代际平文可安装**：hwt-gt2e 与 Gadgetbridge 的安装流程直接处理 ZIP 和 `com.huawei.watchface` 二进制，未见 GT2/GT2e 上需要破解外层加密 [R61][R62][R72]。
- **存在加密/签名扩展的证据**：
  - filext 统计约 3% 的 `.hwt` 使用 `themeV2Cipher` 二进制格式（平均 13 MB），但这更像华为主题/资源包的加密容器，不可直接当作 GT2 手表表盘常态 [R73]。
  - BlackHatDevX 提取器明确说明不能解密带密码加密的表盘，将“加密表盘解密”列为 TODO [R66]。
  - Gadgetbridge issue #6199 与 HuaSideload 文档记录：HarmonyOS 6.1 及以后部分新手表要求华为服务器按次签名表盘，直接传输不会显示 [R49][R50]。
  - WristMirror 文档：部分固件的下载/接纳流程检查授权、账号/设备绑定和内容摘要；其“替换已有表盘资源槽”是固件行为允许下的替代路径，并非关闭验签 [R72]。
  - Band 9 的 `hashCode` 前三段是文件 SHA-256，第四段是固定常量：属于**完整性校验/元数据**，不构成密码学签名；GT2 代际包是否有 `hashCode`/`ability.xml` 需要以实际包为准 [R65]。
- **结论**：公开资料没有证明 GT2 历史 `.hwt` 带强加密/签名；也没有证据表明 GT2 的 11.x 固件引入了服务器按次签名。**把“当前固件是否仍接受自制平文 `.hwt`”列为机主实机确认项**，在确认前只做离线解析和备份，不批量装机。

### 3.4 工具与仓库清单（owner/repo、状态与适用性）

> 状态数据来自 GitHub 页面/API 查询，日期 2026-12-15；星数为近似值；“未在设备上验证”指作者自述或缺少实机证据。

| 仓库（owner/repo） | 语言/许可 | 最近更新 / stars | 目标与能力 | 对 GT2 46 mm 的适用性 |
|---|---|---|---|---|
| `Silenttttttt/hwt-gt2e` | Python；无 license 文件 | 2026-05-19；2★ [R61][R62] | GT2e（454×454，HWHD02）表盘工具：查看、提取图片、检查二进制、用模板把照片做成 `.hwt`、经 Gadgetbridge/Health 推送；`docs/WATCHFACE_RESEARCH.md` 是详细格式笔记 | **高**：同分辨率/同代号；作者仅在 GT2e 测试，LTN-B19 需复验；模板法不能自由改布局 |
| `404foundOwO/huawei-watchface-editor` | JavaScript/浏览器；MIT | 2026-12-02；0★ [R63][R64] | 浏览器表盘编辑器；支持 Band 6–10、Watch Fit/Fit2/Watch D、GT2/GT2 Pro/GT3/4/Watch 3/4；`FORMAT.md` 记录格式、值代码、AOD 限制；`hwbin.py`/`dump.py` 检查与打印 | **中高**：README 说 GT2 390/454 与 Theme Studio 输出一致，但**只在 Band 8 实机验证**；可在 GT2 46 mm 上做小规模模板测试 |
| `daiyuxiang520/band9-watchface-generator` | Python；NOASSERTION | 2026-11-04；0★ [R65] | 华为手环 9（HWHD07）表盘生成器；`FORMAT.md` 详细记录容器、FAT、RLE、protobuf、value_type、AOD、自检清单 | **中**：字段与设计方法可借鉴；HWHD07 的槽位尺寸（001=126×238）和部分 value_type 不可直接套 GT2 |
| `BlackHatDevX/Huawei-Watchface-Extractor-Python` | Python；MIT | 2023-09-17；16★ [R66] | 从 `.hwt`/`com.huawei.watchface` 提取图片；声明不支持密码加密表盘 | **中**：适合快速提取素材/样本分析；不生成表盘 |
| `jgreffe/HuaweiWatchfaceExtractor` | C#/Windows 可执行；GPL-3.0 | 2020-10-13；27★ [R67] | 拖放提取 HWT/图上资源 | **中低**：旧工具，适合提取；不适用于生成 |
| `wyjstar/hwt_unpacker` | Python/脚本；GPL-3.0 | 2019-07-07；2★ [R68] | 批量解包 GT/Honor Watch 主题，提取图片；不支持 XML 解包 | **低中**：早期工具，格式可能只覆盖旧包 |
| `NanoGolum/HuaweiWatchfaceRepacker` | Delphi/Windows；无 license | 2025-02-10；4★ [R69] | Windows 控制台工具，解包/重打包 `.hwt`；作者主要在 GT3 验证 | **中低**：可借鉴重打包思路；GT3 格式与 GT2 有差异 |
| `Apiratchai/stia-hwt-packer` | Python；NOASSERTION | 2026-10-03；0★ [R70] | 为 Huawei Watch Fit（280×456，HWHD06）从零打包 `.hwt`（Linux，无需 Theme Studio） | **低**：屏幕/包结构不同，设计方法有参考价值 |
| `leeorichi/huawei-watch-face-maker` | 脚本/说明；无 license | 2024-10-04；2★ [R71] | 使用 Theme Studio 从提取资源制作新表盘、用修改版 Health 导入 | **低**：依赖 Windows 工具与修改版 App，不作为推荐主路径 |
| `Escosis/WristMirror` | Kotlin/Android；Apache-2.0（独立实现） | 2026-12-13；93★ [R72] | 华为表盘管理/安装：直装（新资源 ID）与替换已有表盘槽；支持兼容表盘协议的 WATCH/GT/FIT/BAND；内置华为 ID 配置与脱敏日志 | **中高**：可用于新固件表盘安装研究；需确认 GT2 11.x 是否适用；涉及账号键，日志不可直接入库 |
| 华为官方 Theme Studio / hwtTool | Windows/macOS；专有 | 持续维护 [R75][R76][R77] | 官方表盘设计、打包与自检；GT 系列表盘支持；测试安装需设计师权限华为 ID | **高（制作）**：官方工具可生成合规 `.hwt`；不能做原生应用/系统修改 |
| Facemaker（第三方） | Windows 商业工具 | 见网站 [R74] | 第三方 HWT 制作/导出/直接安装；支持多种华为手表 | **参考**：商业闭源，仅作对照 |

**工具选择建议**：离线解析/生成优先 `hwt-gt2e` 的文档与代码 + `404foundOwO` 的 `hwbin.py`/`dump.py`；官方打包用 Theme Studio 验证兼容性；不要在仓库内分发第三方/官方表盘模板（版权与许可风险），模板由使用者本地准备或只用自制资源。

### 3.5 在 LTN-B19 上的已知限制与待确认项

- **确认屏幕代号**：GT2 46 mm 应为 HWHD02；从机主手机/手表的任一官方表盘包里读取 `description.xml` 即可确认，不要只凭型号表推断。
- **确认包大小/编码上限**：GT2e 的 690 KB 是实测经验值，不一定等于 GT2 46 mm 的固件上限；先用小图、低复杂度模板做探针。
- **确认 AOD 行为**：GT2 支持 AOD，但第三方表盘的 AOD 渲染由固件控制；不同固件版本可能忽略 `ambient_mode` 或只接受特定值。
- **确认新固件是否仍允许平文 `.hwt`**：若 11.2.15.10 或后续版本引入授权/摘要检查，Gadgetbridge 直装可能失效，需要参考 WristMirror 的“替换已有普通表盘槽”路径或改用官方 Theme Studio 测试通道；不要假设可绕过服务器签名。
- **不要直接套用 Band 9 的 `hashCode`/`ability.xml`/槽位尺寸**：那是 194×368、HWHD07 的实机观察，与 454×454 不同 [R65]。

---

## 4. 固件分析与嵌入式研究工具链

### 4.1 GT2 固件包与当前已知结构

- **版本与来源**：公开可取的 GT2 完整包示例是 `cnoim/ltn_b19_1_0_13_20` 的 release `full`（三件套：`filelist.xml` 809 B、`changelog.xml` 55,642 B、`Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk` 180,205,441 B）。该版本较旧（构建日期 2021-08-14），不代表当前 11.x 固件；11.x 包（如 11.2.15.10、11.0.16.10）体积/组件结构可能变化，需从官方升级流程捕获并记录版本/哈希 [R29][R52][R53][R56]。
- **外层清单 `filelist.xml`**：组件名 `com.huawei.LTN-B19.firmware`，每个文件记录 `spath/dpath/operation/md5/size/packageName/versionName/versionCode`（更新代际可能增加 `sha256`/`osVersion`）；Gadgetbridge 按该清单校验并选择 `.bin.apk` 载荷 [R55][R56]。
- **`.bin.apk` 内层（公开分析，待独立复现）**：见 2.5 节；头部含代号/版本/构建时间/组件表，后面是压缩载荷。**尚未找到公开的 GT2 `.bin.apk` 专用解包脚本**；这是可增量贡献的工具方向。需要注意：
  - 头部自称 `Latona`（GT2 代号），文件扩展名 `.apk` 只是命名习惯，不代表 Android 包；
  - 组件表的 16B 名称如 `B500`、各组件版本字符串和 16+16B 哈希，是识别 MCU/BT/DSP/APP 子镜像的关键线索；
  - “前 256 KB 无独立签名块”不等于“整个包没有签名”；签名信息可能在组件表之后、载荷尾部、或由外层 manifest/设备端校验承载 [R56]。
- **固件本体获取**：除第三方镜像站（需要登录/可能限速，未使用）外，两条合规路径是：
  1. 机主在自用手机用官方 Health 触发一次更新，在传输前从 App 存储中保存 `filelist.xml` 与 `.bin.apk`（只保存、不修改、不重放），记录来源、版本、字节数与 MD5/SHA-256；
  2. 使用公开仓库已发布的完整包（例如上例），只离线读取并核对清单中的 MD5，不安装到手表。
- **仓库卫生**：`AGENTS.md` 明确不提交华为专有固件原文件。`data/` 只放版本、来源链接、SHA-256/MD5、组件表摘要等元数据；原始包只放本机 `local/`（已 gitignore）。

### 4.2 静态分析流程与工具

| 阶段 | 工具 | 用途与说明 |
|---|---|---|
| 容器/文件识别 | `file`、`binwalk`（v3，Rust）、`unblob`、`7z`/`unzip`、自写 Python 结构解析 | 识别 ZIP 外层、`.bin.apk` 自定义头、压缩段熵值、可能的 gzip/LZMA/zstd 载荷；binwalk/unblob 擅长嵌入式固件递归解包，但自定义头仍需按字段解析 [R80][R81] |
| 字符串与元数据 | `strings`（UTF-8/UTF-16/ASCII）、`xxd`、`hexdump`、`grep` | 找版本、模块名、日志路径、错误码、组件名、地址线索 |
| 反汇编/反编译 | Ghidra（免费开源）、IDA Pro（商业）、radare2/rizin、objdump/LLVM | ARMv7-M / Thumb-2 分析；Ghidra 可加载 raw binary 并指定 ARM:LE:32:Cortex 或 ARM Cortex-M 内存映射 [R82][R88] |
| 架构参考 | ARMv7-M Architecture Reference Manual、Cortex-M4/M7 TRM | 判断向量表、Thumb 指令、异常/中断向量、内存映射约定 [R86] |
| 可执行格式/容器 | `pyelftools`、`lief`、protobuf 解析、Python `struct`/`construct`、Kaitai Struct | 解析 ELF/PE（若有）、protobuf 布局、TLV、固件头部；构造可复现解析脚本 |
| 模拟/仿真（有限） | Renode、QEMU（对具体 STM32L4/Hi1132 需自建 machine/peripheral，不能指望开箱运行） | 适合验证纯算法/解析逻辑；对手表完整固件（显示、蓝牙、电源）通常不现实，仅作 HLE/单测辅助 |
| 差分/版本比对 | `bsdiff`/`xdelta`、`radiff2`、哈希清单 | 比较不同版本组件表、大小与代码差异，定位新增功能与校验逻辑 |

**建议的离线分析顺序（针对 GT2）：**

1. **外层**：`unzip`/脚本拆分 `filelist.xml` 与 `changelog.xml`；记录版本、MD5、大小；核对 `filelist.xml` 与实际文件一致。
2. **`.bin.apk` 头部**：按已知字段解析 `magic`、代号、版本、日期、组件数量与每个组件表项（id、offset、size、name、hash、version）；画出偏移布局图；检查 `16 + xmllen...` 类似的自洽条件是否成立（对标已知结构）。
3. **载荷定位与解压**：对从组件表/头部结束到文件尾的区域做熵分析与签名扫描（gzip `1F 8B`、zstd `28 B5 2F FD`、xz、lz4、LZMA、自定义压缩）；尝试 `binwalk`/`unblob` 自动识别，失败则用差分/已知明文（组件版本字符串等）推断。
4. **子镜像识别**：寻找 ARM Cortex-M 向量表特征（初始 SP 落在 SRAM 区、复位向量为奇数 Thumb 地址）、字符串、Huawei/LiteOS 符号；用 Ghidra 按候选基址加载，交叉验证函数/字符串引用。
5. **LiteOS 特征**：开源 LiteOS 内核的函数/字符串/错误信息可用于 FLIRT 式签名或字符串匹配（例如 `LOS_` 前缀、任务/内存管理错误串、Shell 命令表），但 GT2 是私有分支/裁剪版本，命中率未知；LiteOS 源码仅作参考 [R16]。
6. **组件对应关系**：`Latona_mcu_bt_dsp_app_*` 暗示 MCU（STM32L4R9）与 BT/DSP（Hi1132）都有独立组件；需要结合组件表名称/版本与后续真机调试来对应，不要假设单一固件镜像。

### 4.3 动态/硬件调试接口与工具

> 以下工具是通用嵌入式工具链；**GT2 LTN-B19 的调试焊盘、测试点、是否封胶/灌封、保护位状态均无公开确认**。拆机会破坏防水与保修，且可能导致不可恢复的变砖；仅建议在备用机上、有完整备份与恢复方案后由机主本人操作。

- **SWD/JTAG 调试器**：
  - STM32L4R9 支持标准 SWD/JTAG；常用低成本调试器：ST-Link V2/V3、CMSIS-DAP（如 Raspberry Pi Debug Probe）、Black Magic Probe；高端：Segger J-Link。软件侧 OpenOCD 支持上述多数调试器；ST 官方 STM32CubeProgrammer 支持 ST-Link 读保护/读写/选项字节管理 [R83][R85][R13]。
  - 若板上有测试点/未使用的 SWD 焊盘，先只做**只读识别**（读取 IDCODE、芯片型号、RDP 状态），不要一开始就执行 `unlock`/擦除；STM32 从 RDP1 解除到 RDP0 会全片擦除，RDP2 不可逆 [R13]。
  - Hi1132 的调试接口未公开，不建议盲探。
- **UART/串口与逻辑分析**：
  - 3.3 V USB-TTL（FT232/CP2102/CH340 等）+ 逻辑分析仪（Saleae 兼容、DSLogic 等）可捕获启动日志、Shell（若 LiteOS Shell 启用）、外设通信。LiteOS 开源版含 Shell 组件，但 GT2 固件是否在物理引脚暴露 UART 未知 [R16]。
  - 只能在确认电压（1.8 V/3.3 V）后接线；不要直接用 5 V TTL 或探针驱动未知引脚。
- **存储读取**：
  - 公开拆解显示 GT2 Pro 使用 4 GB eMMC（Toshiba THGBMNG5D1LBAIK）及 MXIC Flash、AP Memory RAM；GT2 46 mm 参数为 4 GB eMMC [R1][R8]。eMMC 为 BGA 封装，通常需要拆焊/ISP/专用座读取，难度和风险远高于 SPI NOR；不要按 GT1 的 SPI NAND 思路处理。
  - STM32L4R9 内部 2 MB Flash 可能存放启动/核心代码；外置 eMMC 可能存放音乐、资源、表盘和升级暂存，但具体分区未知 [R11][R55]。
  - 通用工具：`flashrom`（SPI NOR/部分编程器）、CH341A/NeoProgrammer、SD/MMC/eMMC 读卡器或专业编程器（如兼容 eMMC 的座子/ISP 方案）[R84]。**先确认芯片型号与在位读取可行性，不要为了读 eMMC 直接拆主控。**
- **蓝牙抓包（GT2 优先经典蓝牙）**：
  - Android 开发者选项开启“蓝牙 HCI 信息收集日志”，抓 `btsnoop_hci.log`（同时包含 BR/EDR 与 BLE）；GT2 用 Wireshark 看 SDP + RFCOMM/L2CAP 与 LPv2 帧头，GT1/手环 BLE 路径才看 ATT/GATT。硬件 BLE sniffer（如 nRF Sniffer）只抓 BLE 广播/ATT，不适合作为 GT2 主通道；经典蓝牙抓包可用另一台设备的 HCI 日志或专用 BR/EDR sniffer。协议解析可复用 Wireshark + 自写 LPv2 dissector（当前没有现成 GT2 dissector，需按 2.3 节实现）。
  - 对接 Gadgetbridge 时可抓 Android logcat（`adb logcat`）与 Gadgetbridge 的调试日志；**日志中绝不能包含未打码的蓝牙 MAC、SN、账号 ID、密钥**，发布前必须脱敏 [R37][R39]。
- **动态 hook/手机侧**：
  - 对 Huawei Health APK 的动态分析需要 root + Frida；或在未 root 手机使用 `adb logcat`、HCI snoop、修改版 App 的安装包分析（不推荐来源不明的修改版 App）。SBA 演讲给出了 Frida 解密 SQLCipher 数据库的范例 [R33]。

### 4.4 可复现的开源项目/教程（可迁移流程）

| 项目/文章 | 可复现内容 | 对 GT2 的借鉴点 |
|---|---|---|
| opengt（`Sagiroth/opengt`）[R54][R55][R56][R57] | 第一代 Watch GT 的 LPv2 codec、BLE 只读观察、表盘构造、固件包/OTA 服务器静态分析、缺口分析 | 最直接的方法论模板：如何只读观察、如何记录证据分级、如何分析 Huawei Health APK 与 OTA；注意 GT1 是 STM32L4R9 + SPI NAND，不等于 GT2 双芯 |
| Gadgetbridge 文档与源码 [R35][R36][R37][R38][R40] | Huawei/Honor 设备支持矩阵、安装器、协议与特定设备问题、蓝牙抓包逆向教程（new gadget） | 协议字段与行为以最新源码为准；可复用其 installer/日志/测试用例 |
| SySS《Firmware Analysis of the COROS PACE 3》[R87] | 从 FCC 内部照片、HTTP OTA 抓包、binwalk/strings 到蓝牙分析的完整流程 | 对 GT2 的启示：先拿官方/公开固件，做容器与字符串分析，再看蓝牙/校验；FCC 文件可作硬件参考 |
| AnvilSecure《Compromising Garmin's Sport Watches》[R88] | 解析 Garmin `.GCD` 容器提取 `FW_ALL_BIN`，binwalk 熵分析，Ghidra 按 ARM:LE:32:Cortex 加载并找内存映射，分析 Monkey C VM | 对 GT2 的启示：自定义容器 → 提取 ARM 镜像 → Ghidra 指定基址/Thumb；同时说明大厂设备即使固件可读，也有应用层签名沙箱 |
| Garmin GCD 格式文档与 `garmin-gcd-toolkit` [R89][R90] | 从 byte-level 观测记录容器头、记录表、长度字段与未知项，附带 CLI 分析 | GT2 的 `.bin.apk` 也应做成类似的“公开格式笔记 + 解析 CLI + 熵/ARM 启发式” |
| PineTime / InfiniTime 文档 [R94][R95][R96] | SWD 引脚/探针接线、解锁/读保护擦除、MCUBoot 双槽/回退/恢复固件、Gadgetbridge OTA/DFU | 安全研究流程的黄金标准：先备份/验证恢复路径，再改固件；GT2 的恢复能力未知，更应保守 |
| Wear OS 官方调试文档 [R97] | 开发者选项、无线 ADB 配对/连接 | 反面对照：GT2 无 Android/ADB/Wi-Fi 调试，不能套用 Android 手表刷机流程 |
| 华为 PSIRT 公告与 CVE 数据库 [R60] | 搜索华为手表 CVE 的公开入口 | 目前公开手表 CVE 不针对 GT2 的固件/启动链；不要把手机/Android 手表漏洞当作 GT2 证据 |

### 4.5 建议的安全研究阶梯（由低风险到高风险）

1. **L0 公开资料与版本取证**：读取手表版本、收集官方 `filelist.xml`/`changelog.xml`（不传输修改固件）、统计版本/哈希；建立 `data/` 目录的固件版本索引（仅元数据）。
2. **L1 离线包解析**：写独立脚本解析 `.bin.apk` 头/组件表与 `.hwt`；对解析结果做自检（边界、哈希、长度自洽）；对压缩载荷做熵/魔数分析；不运行/不刷写。
3. **L2 无创蓝牙观察**：用官方 App 正常操作时抓 HCI log / Gadgetbridge 日志；GT2 确认 SDP/RFCOMM 服务、LPv2 握手分支（普通/HiChain）、是否加密、表盘安装与 OTA 命令序列；仅做被动记录或使用 Gadgetbridge 的正常功能，不重放/不 fuzz。
4. **L3 官方功能互操作**：在机主同意下用 Gadgetbridge 完成配对、同步、安装自制小表盘（非破坏性，先备份当前表盘）；验证 GT2 11.x 的表盘/协议兼容性。
5. **L4 硬件只读识别**：仅在备用机/牺牲板上拆机，拍照记录主板/测试点，测量电压与连续性，尝试只读读取芯片 ID/RDP 状态；不擦除、不写选项字节。
6. **L5 受控实验**：只有在取得完整可恢复备份、确认调试接口未锁、明确恢复路径后，才考虑 RAM-only/可回滚实验；**永远不要在主用机上试验未签名的固件或改机**。

---

## 5. 跨领域类比与可迁移方法

> 本节关注在 GT2 上哪些方法可以复用、哪些前提不同，不追求复制其他产品的破解结论。下表“迁移假设”全部属于需验证的工程假设。

### 5.1 横向对比

| 生态/设备 | 系统与固件 | 表盘/应用路径 | 认证/签名 | 调试/刷机路径 | 相同点 | 关键不同点 | 可迁移方法与假设 |
|---|---|---|---|---|---|---|---|
| **Huawei Watch GT1（FTN-B19/Fortuna）** | LiteOS；STM32L4R9（拆解）+ 独立蓝牙方案 [R55] | `.hwt` + Gadgetbridge；opengt 用天气字段驱动表盘数值 [R54] | LPv2 握手/绑定；无公开 SDK/刷机路径 | 无公开 dump/调试路径 [R55][R58] | 同厂商、同 LPv2、同表盘生态；GT1 是 GT2 的前代 | GT1 无 Kirin A1，硬件/固件组件不同；GT1 的挂起结论不能直接当 GT2 结论 | 复用 LPv2 解析、只读观察、表盘数据槽思路；**先验证 GT2 是否存在同类天气/数据绑定** |
| **Huawei Watch GT2e / GT3 / 新手表（HarmonyOS）** | GT2e 与 GT2 同为 454×454/HWHD02；GT3 起为 OpenHarmony 轻量手表 [R50][R61] | GT2e：Gadgetbridge/Health 安装 `.hwt`；GT3+：应用为签名 `.bin`（OpenHarmony HAP/lite app），表盘格式出现 `watchface.bin`/XML [R50][R51][R64] | GT3+ 应用需华为开发者证书 + 含手表 UDID 的 debug profile；HarmonyOS 6.1+ 表盘需服务器按次签名 [R49][R50][R51] | GT3+ 可通过 BLE 0x28 安装已签名应用；无公开固件刷写 | 同 LPv2 传输/加密家族；表盘/应用管理服务相似 | GT2 是旧 LiteOS 代际，不应套用 GT3 应用签名/格式；GT2e 工具在 GT2 46 mm 上的实机证据不足 | 借鉴 GT2e 表盘格式/安装流程；借鉴 WristMirror 的资源 ID/替换思路但须实机验证；不要把 GT3 的 UDID 签名流程当 GT2 可用方案 |
| **Huawei FreeBuds 3/4i（Kirin A1 生态）** | FreeBuds 3 首发 Kirin A1；FreeBuds 4i 文档/社区逆向 | 无表盘；设置/ANC/电量等通过 BLE 控制 [R98] | 华为私有协议（与 LPv2 类似的 MBB/TLV 家族）；部分需配对/加密 | 无公开固件刷写；通过手机 App/开源 FreeBuddy 控制 | 同厂商、同芯片家族/协议思路；APK 逆向 + BLE 抓包方法一致 | 耳机无显示/表盘/传感器数据同步，固件与调试面完全不同 | 复用 APK 静态分析、TLV 编码、Gadgetbridge/FreeBuddy 的协议抽象方法；**假设** Hi1132 的蓝牙协议栈在耳机/手表间有共通设计，但不能证明手表固件可互刷 |
| **Amazfit Bip（Huami）** | 专有 RTOS；`*.fw`/`*.res`/`*.ft`/`*.gps` 分离文件 [R92] | 从 Mi Fit APK/assets 或 OTA 缓存取固件；Gadgetbridge FW/App Installer 刷写；表盘资源文件独立 | 服务器配对 + auth key（新设备从 Zepp/小米账号/数据库/日志获取），旧设备无加密 [R93] | Gadgetbridge 可刷写/降级（有变砖风险，文档记录过 beta 固件变砖）[R92] | 都是 BLE 可穿戴、用 Gadgetbridge 做替代客户端、固件/资源包按版本管理 | Bip 固件可被开发者直接刷写且可降级；华为 GT2 没有公开固件刷写/恢复路径，且签名/保护更可能强制 | 借鉴版本/哈希矩阵、OTA 前保存包、表盘资源格式逆向；借鉴 auth key 的“每设备/重置失效”概念用于脱敏与备份策略；**切勿**把 Bip 的刷机步骤迁移到 GT2 |
| **Xiaomi Mi Band / Zepp OS（跨品牌）** | 专有 RTOS；固件/资源包通过厂商 App OTA | 表盘格式为专用 `.bin`；Gadgetbridge/第三方工具；Zepp OS 有 JS 应用框架 [R93] | 云侧 auth key/账号绑定；部分旧设备用账号 ID 当 key | 无公开固件刷写；主要靠 BLE 协议互操作与表盘编辑 | 同为闭环可穿戴生态；auth key/配对与厂商 App 的解耦方法成熟；Gadgetbridge 支持多品牌 | 表盘格式/协议/服务 ID 完全不同；Zepp OS 应用模型与 GT2 LiteOS 不同 | 迁移“先抓包/APK 逆向，再实现开源客户端”的方法；迁移 auth key 脱敏与配对状态管理经验；不迁移格式/命令 |
| **PineTime / InfiniTime** | 开源硬件 + InfiniTime（FreeRTOS/Mynewt 生态）、MCUBoot [R94][R95][R96] | 开源表盘/应用；DFU ZIP 经 Gadgetbridge/NRFConnect 或 SWD 烧写 | 开放固件签名/校验模型；MCUBoot 镜像验证 + 用户确认；SWD 可解锁（会擦全片）[R94][R96] | 暴露 SWD 测试点（开发套件），pogo pin 夹具，可读保护解锁；有 recovery 固件与回退 | 都是 Cortex-M 可穿戴、BLE OTA/DFU、Gadgetbridge 生态、表盘/固件包大小校验 | PineTime 开放原理图/固件/调试口，GT2 闭源且调试口/保护未知；PineTime 可回退，GT2 官方不支持版本回退 [R24] | 迁移“先备份→校验→可回退→再实验”的安全流程；迁移 SWD/OpenOCD 接线与只读识别方法；**假设** GT2 若暴露 SWD 可参照但需先确认保护位 |
| **Garmin（Connect IQ）** | 专有嵌入式系统；`.GCD` 固件容器，`FW_ALL_BIN` 内含 ARM Cortex 代码 [R88][R89] | Connect IQ 应用 `.prg` 由 Monkey C 编译、RSA 4096 开发者密钥签名；可侧载到 `GARMIN/APPS` [R91] | 应用签名 + 商店审核；固件容器有校验/描述符；CIQ 沙箱 [R88][R91] | 无公开固件刷写；社区解析 `.GCD` 用 Ghidra 静态分析，不修改设备固件 | 闭源、签名应用生态、固件容器被逆向分析；方法可借鉴 | Garmin 有官方 SDK/侧载入口（受控），GT2 没有原生应用 SDK；Garmin 固件容器格式已较完整公开，GT2 `.bin.apk` 仅初步分析 | 迁移“自定义容器→提取 ARM 镜像→Ghidra 加载/内存映射”的静态流程；迁移“表盘/应用是受限数据面”的预期；不迁移刷机 |
| **Wear OS（Android 手表）** | Android/Wear OS；应用 APK，ADB 调试/无线调试 [R97] | 官方 SDK/应用商店；可 adb 安装调试应用 | Android 应用签名；部分设备有 bootloader 解锁政策 | 开发者选项 + 无线/ USB ADB；部分机型可解锁 bootloader（厂商相关）[R97] | 都是手腕设备，都涉及表盘/应用分发、蓝牙/健康数据 | GT2 没有 Android、ADB、Wi-Fi、USB 数据口；XDA/社区资料也指出 GT2 无 USB/WLAN 连接方式 [R20] | 仅迁移“版本化/分区/恢复”概念与“不要混淆攻击面”的教训；**禁止**把 ADB/fastboot/root 教程套到 GT2 |

### 5.2 可迁移的方法论总结

1. **先应用层、后固件层**：SBA 与 opengt 都显示，分析手机 App（APK 反编译 + HCI snoop + Frida）比直接逆向手表固件成本低得多；GT2 的协议/表盘/OTA 知识基本都能先从 Huawei Health 与 Gadgetbridge 得到 [R33][R56]。
2. **格式逆向的“最小可验证单元”**：对 `.hwt`/`.bin.apk` 这类自定义容器，先做 byte-level 记录（固定头、长度字段、偏移表、校验和）→ 写解析/生成器 → 用自检/真机小样本验证；Garmin GCD 与 band9 的 `FORMAT.md` 是很好的范式 [R65][R89][R90]。
3. **签名/加密分层判断**：不要把“包里有哈希”当成“有签名”，也不要把“社区能装自制表盘”当成“固件不验签”。Garmin CIQ、HarmonyOS 6.1 表盘、GT3 应用签名、Huami auth key 都说明：分发/配对/固件三层各有独立校验 [R49][R50][R51][R91][R93]。
4. **恢复能力决定实验上限**：PineTime 有 SWD + MCUBoot recovery；Amazfit Bip 可重刷但仍有变砖案例；GT2 官方不支持回退、无公开恢复镜像。因此 GT2 的研究顺序应是“离线 → 无创抓包 → 官方接口互操作 → 备用机硬件只读”，避免在主用机上测试不可逆操作 [R24][R92][R94]。
5. **数据驱动表盘的“旁路通道”思路（需验证）**：opengt 在 GT1 上复用表盘绑定的天气字段，实现无需重装表盘的动态数值更新（通过 Gadgetbridge weather intent 写入三个天气值）[R54]。**迁移假设**：GT2 表盘是否暴露可写的天气/Health 数据槽、Gadgetbridge 的天气集成是否对 GT2 生效，需要先做大表盘字段抓包与探针测试；若成立，可做不依赖修改固件的表盘数据展示实验，但不应把它当系统级 hack。
6. **凭证与日志的工程卫生**：华为账号 ID、auth key、蓝牙 MAC、SN 等与设备/账号绑定；Gadgetbridge 与 Huami 文档都显示重置/解除配对会使旧 key 失效，日志中容易泄露。项目应把脱敏工具/模板作为基础设施，避免事后清理 [R39][R93]。

---

## 6. 项目定位建议（按优先级）

> 原则：**不重复造 Gadgetbridge / lpw2 / 表盘编辑器 / Theme Studio 的轮子**；把精力放在 “GT2 46 mm（LTN-B19）专属、可验证、可脱敏、可复现” 的增量资料与工具上。以下按优先级给出 5 条建议。

### 建议 1（最高）：做“GT2 46 mm 已验证事实库 + 版本/差异矩阵”，不做通用客户端

- **缺口**：现有资料高度分散在 Gadgetbridge、lpv2 Wiki、hwt-gt2e（GT2e）、opengt（GT1）、WristMirror（新固件）、华为开发者文档和媒体评测中；很多结论只对 GT2e/GT1/GT3/Band 成立，GT2 46 mm（LTN-B19）与固件 11.x 的专门实机证据很少。
- **做法**：
  - 在 `docs/02-software/` 维护“事实表”：每条写清适用范围（LTN-B19 vs GT2e vs GT1）、固件版本、手机 App 版本、证据等级、来源链接、是否实机复现；
  - 在 `data/` 建 `firmware/` 索引（版本、地区、型号、来源、字节数、MD5/SHA-256、组件表摘要），只放元数据，固件本体留 `local/`；
  - 维护 `docs/05-resources/` 链接清单并标注仓库状态（stars/last update/license），定期更新；
  - 明确禁止事项：不提交固件/第三方表盘、不提交华为账号 ID/密钥/未脱敏抓包。
- **增量价值**：成为“GT2 46 mm 一本通”，让后来者不用在 GT1/GT2e/GT3 的资料里踩坑；这是其他仓库没有做的整合与实机验证工作。

### 建议 2：实现两个轻量离线解析/校验脚本（`.bin.apk` 头解析 + `.hwt` GT2 校验器）

- **缺口**：目前没有公开的 GT2 `.bin.apk` 专用解析器；`hwt-gt2e` 面向模板替换、`404foundOwO` 面向浏览器编辑且 GT2 未真机验证；缺少针对 HWHD01/02 的“解析 + 自检 + 版本差异对比”命令行工具。
- **做法**：
  - `scripts/gr2_fw_probe.py`（名称可再定）：解析 ZIP `filelist.xml`、校验 MD5/大小、解析 `.bin.apk` 头（magic/代号/版本/日期/组件表/偏移/哈希），输出 JSON/表格与熵分析；不修改固件、不打包、不刷写；对未知字段明确标 `unknown` 并保留原字节范围；优先兼容公开 `ltn_b19_1_0_13_20` 样本，后续版本按差分扩展。
  - `scripts/hwt_inspect.py`：检查 ZIP 条目、`description.xml` 屏幕代号（HWHD01/02）、16 字节头与长度自洽、FAT/图片块解码与终止位置、资源引用完整性、预览图存在性；复用 `hwt-gt2e`/`404foundOwO` 文档中的字段，但仅保留本仓库自写代码并对上游署名引用（注意对方 license：hwt-gt2e 无 license，不能直接拷贝代码；应独立实现算法并按事实性格式实现）。
  - 先写离线单元测试（构造最小合法/非法样本），确保不会误改原包；向 Gadgetbridge/上游 issue 回报发现的 GT2 差异。
- **增量价值**：直接服务 L1 安全阶梯，别人可复现解析；未来可作为 GT2 固件版本比对/表盘自检的基础工具。

### 建议 3：写清“安全实验阶梯 + 可逆性/风险矩阵”，把恢复与备份前置

- **缺口**：社区（尤其 GT1 时代）常见“先刷再说/先拆机”的讨论；GT2 没有公开恢复镜像，官方也不支持降级 [R24][R58]，但项目文档目前缺少明确的风险闸门。
- **做法**：
  - 在 `docs/03-hacking/` 给出分级（L0 离线 → L1 只读解析 → L2 无创抓包 → L3 官方/GB 互操作 → L4 备用机只读识别 → L5 受控实验）与每一级的进入/退出条件、证据保存要求、禁止动作；
  - 给出“操作前检查表”：电量、备份（官方表盘/数据/当前表盘列表）、恢复路径、是否为备用机、是否可接受变砖、脱敏检查；
  - 明确 STM32 RDP1→RDP0 全擦、RDP2 不可逆、eMMC 读取难度、不向主用机发送修改固件等红线 [R13]；
  - 记录官方“升级后不能回退”的事实，提醒机主谨慎升级/降级（无官方降级路径），并在更新前记录当前版本/表盘。
- **增量价值**：这是 handbook 相对零散论坛帖子的核心差异化；让机主在可控风险下做验证，避免把“研究”变成“变砖”。

### 建议 4：建立机主实机确认流程与脱敏抓包/日志模板（数据落 `data/` 或本地）

- **缺口**：GT2 46 mm 的很多关键问题（11.x 表盘安装、握手加密模式、AOD 兼容、应用市场、HWHD 代号）只需机主在手机上做少量非破坏性操作即可澄清，但资料中没有人系统整理成清单。
- **做法**：
  - 按本笔记末尾“机主可做的实机确认清单”执行：只读版本/代号，用官方 App 正常同步时抓 HCI log 确认经典蓝牙 SDP/RFCOMM 与 LPv2 交互，用 Gadgetbridge 做一次无 vendor 配对与自制小表盘安装测试（先在手表设置里记下当前表盘，保留恢复方式）；
  - 提供脱敏脚本/规则：去掉蓝牙地址、SN、账号 ID、设备 UUID、抓包中的密钥/签名；原始日志只留 `local/`，`data/` 只放脱敏样本与结论；
  - 将结果回填到第 2.7 节“已验证 vs 未验证”表与第 3.5 节限制表。
- **增量价值**：把“公开资料整理”升级为“经 LTN-B19 实证的 handbook”，并形成可持续更新的数据闭环。

### 建议 5：做跨代/跨品牌方法索引，明确“不可迁移边界”

- **缺口**：搜索 GT2 破解时很容易把 GT1（STM32L4R9+SPI NAND）、GT2 Pro（同代不同型号）、GT2e（表盘工具目标）、GT3（OpenHarmony 轻量应用签名）和普通 Android 手表的结论混在一起。
- **做法**：
  - 在 `docs/` 增加一页“设备/代际差异与迁移边界”：列出 GT1、GT2 42/46、GT2e、GT2 Pro、GT3/4、Watch 3、Band 系列、FreeBuds 的 SoC/系统/表盘代号/应用模式/签名要求/可迁移点与禁止类推点（可直接用本笔记第 5 节表格扩展）；
  - 把跨领域方法写成“流程模板”，避免写成可照搬的“操作教程”：APK 逆向 + HCI 抓包、容器解析 + Ghidra 加载、Gadgetbridge 设备支持流程、脱敏与版本取证；每个模板注明来源与前提条件；
  - 后续若做表盘数据槽/OPenGT 式动态数据实验，先在 GT2 上验证天气/健康字段绑定，再决定是否投入。
- **增量价值**：降低新读者的信息误用成本，避免重复踩别人（GT1/GT2e/GT3）已经踩过的坑；同时为未来扩展到 Honor MagicWatch 2 等同源设备留下清晰的迁移判断框架。

---

## 参考来源

> 所有链接均为公开网页，访问日期 2026-12-15。部分页面（论坛/GitHub 仓库/技术博客）内容可能随作者修改而变化；引用时以本文记录的时间点为准。

**硬件、系统与版本**

- [R1] GSMArena — Huawei Watch GT 2 规格页（LTN-B19/DAN-B19、454×454、4GB/32MB、eMMC、LiteOS 等）：https://www.gsmarena.com/huawei_watch_gt_2-9888.php
- [R2] GSMArena — Huawei Watch GT 2 review（OS: Huawei Lite OS）：https://www.gsmarena.com/huawei_watch_gt_2_review-news-40339.php
- [R3] GSMArena — Huawei Watch GT 2 comes with Kirin A1 chipset（42mm 16MB RAM / 46mm 32MB RAM、Kirin A1）：https://gsmarena.com/huawei_watch_gt_2_comes_with_kirin_a1_chipset_and_2_week_battery_life-news-39261.php
- [R4] Notebookcheck — Huawei Watch GT 2 review（Kirin A1/Hi 1132、OS RTOS、LiteOS、356 MHz 音频处理器）：https://www.notebookcheck.net/Huawei-Watch-GT-2-Smartwatch-Review-Stupendously-smart-but-buggy.439541.0.html
- [R5] XDA Developers — Huawei Watch GT 2 with Kirin A1 launched in India（LiteOS、单核 Cortex-M7 200MHz 等摘要）：https://www.xda-developers.com/huawei-kirin-a1-watch-gt-2-dedicated-chipset-wearables-india
- [R6] The Verge — Huawei Watch GT 2 runs LiteOS and lasts up to two weeks：https://www.theverge.com/circuitbreaker/2019/9/19/20873598/huawei-watch-gt-2-liteos-fitness-price-date-specs
- [R7] TechInsights — Deep Dive Teardown of the Huawei Watch GT 2 DAN-B19（STM32L4R9ZI + Hi1132GFCV110）：https://www.techinsights.com/products/ddt-2001-803
- [R8] eWiseTech/EEWorld — Huawei WATCH GT2 Pro disassembly（Hi1132 Kirin A1、STM32L4R9、AP Memory RAM、MXIC Flash、Toshiba 4GB eMMC 等）：https://en.eeworld.com.cn/news/qrs/eic530011.html
- [R9] eWiseTech/与非网 — 华为 WATCH 3 拆解（Hi1132 4.3×4.4mm，集成蓝牙/音频/应用处理器/PMU）：https://www.eefocus.com/article/1423852.html
- [R10] iFixit — Huawei Watch GT 2 (46 mm) Repair（型号 LTN-B19、规格与拆解指南入口）：https://www.ifixit.com/Device/Huawei_Watch_GT_2_%2846_mm%29
- [R11] STMicroelectronics — STM32L4R5xx/L4R7xx/L4R9xx Datasheet（Cortex-M4F、最高 2MB Flash/640KB SRAM、LCD-TFT/DSI）：https://www.st.com/resource/en/datasheet/stm32l4r9ai.pdf
- [R12] STMicroelectronics — STM32L4R9ZI 产品页：https://www.st.com/en/microcontrollers-microprocessors/stm32l4r9zi.html
- [R13] STMicroelectronics — RM0432 STM32L4+ 参考手册（RDP/WRP/PCROP、调试/安全说明）：https://www.st.com/resource/en/reference_manual/dm00310109-stm32l4-series-advanced-armbased-32bit-mcus-stmicroelectronics.pdf
- [R14] STMicroelectronics — AN2606 STM32 系统存储区 bootloader 应用笔记：https://www.st.com/resource/en/application_note/an2606-stm32microcontroller-system-memory-boot-mode-stmicroelectronics.pdf
- [R15] STMicroelectronics — AN3155 STM32 USART bootloader 协议：https://www.st.com/resource/en/application_note/an3155-usart-protocol-used-in-the-stm32-bootloader-stmicroelectronics.pdf
- [R16] GitHub — LiteOS/LiteOS（开源内核，BSD-3-Clause；支持 Cortex-M0/3/4/7 等）：https://github.com/LiteOS/LiteOS
- [R17] Gitee — LiteOS/LiteOS README_EN：https://gitee.com/LiteOS/LiteOS/blob/master/README_EN.md
- [R18] GitHub — openharmony/kernel_liteos_m（OpenHarmony LiteOS-M）：https://github.com/openharmony/kernel_liteos_m
- [R19] OpenHarmony Docs — LiteOS-M Overview（支持 RISC-V/Cortex-M3/M4/M7/M33）：https://gitee.com/openharmony/docs/blob/master/en/device-dev/kernel/kernel-mini-overview.md
- [R20] GitHub — LiteOS/LiteOS issue #630 “SDK for Huawei Watch GT”：https://github.com/LiteOS/LiteOS/issues/630
- [R21] Wikipedia — LiteOS（标注已停止维护）：https://en.wikipedia.org/wiki/LiteOS
- [R22] Huawei — EMUI 10.0 Security Technical White Paper（华为设备安全启动模型）：https://consumer.huawei.com/content/dam/huawei-cbg-site/common/campaign/privacy/whitepaper/emui-10-security-technical-white-paper.pdf
- [R23] Huawei Support — Updating your HUAWEI watch/band：https://consumer.huawei.com/en/support/content/en-us16066728
- [R24] 华为消费者支持 — 华为手表/手环升级版本（设备端/手机端路径、不支持版本回退）：https://consumer.huawei.com/cn/support/content/zh-cn16093876
- [R25] 华为花粉俱乐部（中国区）— HUAWEI WATCH GT 2 46mm 11.2.15.10 版本发布说明（支持下载第三方应用）：https://cn.club.vmall.com/mhw/consumer/cn/community/mhwnews/thread/id_1000030611632/
- [R26] 华为花粉俱乐部（中国区）— HUAWEI WATCH GT 2 42mm 11.2.15.10 版本发布说明：https://cn.club.vmall.com/mhw/consumer/cn/community/mhwnews/thread/id_1000030611664/
- [R27] Huawei Central — Huawei Watch GT 2 46mm is getting second March 2022 firmware（11.2.15.10 第三方应用/锁屏密码等）：https://www.huaweicentral.com/huawei-watch-gt-2-46mm-is-getting-second-march-2022-firmware
- [R28] Wareable — Huawei Watch GT 2 and GT 2e can now download apps via big software update：https://www.wareable.com/news/huawei-watch-gt-2-gt-2e-march-software-update-8738
- [R29] HUAWEI.blog — HUAWEI Watch GT2 erhält Firmware-Update（11.0.16.10，约 75.32MB，触控问题反馈）：https://huaweiblog.de/news/huawei-watch-gt2-erhaelt-firmware-update
- [R30] HUAWEI.blog — Watch GT 2 Firmware bringt neue Funktionen（LTN-B19 1.0.7.16）：https://huaweiblog.de/news/watch-gt-2-firmware-update-mai-2020
- [R31] 华为消费者支持（中国区）— HUAWEI WATCH GT 2 连接手机，华为运动健康App找不到应用市场：https://consumer.huawei.com/cn/support/content/zh-cn16035200/
- [R32] Huawei Central — New 11.0.15.10 firmware update released for Huawei Watch GT 2 (46mm)：https://www.huaweicentral.com/new-11-0-15-10-firmware-update-released-for-huawei-watch-gt-2-46mm

**协议、App 与开源实现**

- [R33] SBA Research — “All Your Fitness Data Belongs to You: Reverse Engineering the Huawei Health Android App”（easterhegg 2019 幻灯片）：https://www.sba-research.org/wp-content/uploads/2019/04/easterhegg19.pdf
- [R34] media.ccc.de — 同主题演讲视频页：https://media.ccc.de/v/eh19-186-all-your-fitness-data-belongs-to-you-reverse-engineering-the-huawei-health-android-app
- [R35] Codeberg — Freeyourgadget/Gadgetbridge 仓库：https://codeberg.org/Freeyourgadget/Gadgetbridge
- [R36] Gadgetbridge — Huawei / Honor gadgets（设备支持状态、已知问题）：https://gadgetbridge.org/gadgets/wearables/huawei-honor/
- [R37] Gadgetbridge — Huawei / Honor gadgets topics（支持功能列表）：https://gadgetbridge.org/basics/topics/huawei-honor/
- [R38] Gadgetbridge — Specifics for Huawei and Honor devices（TruSleep、同步、通知、音乐等）：https://gadgetbridge.org/internals/topics/huawei-honor-specifics/
- [R39] Gadgetbridge — Huawei/Honor pairing（无恢复出厂重新配对、认证键注意事项）：https://gadgetbridge.org/basics/pairing/huawei-honor-pairing/
- [R40] Gadgetbridge — Install firmware & watchface（安装器说明）：https://gadgetbridge.org/internals/features/installer
- [R41] GitHub — zyv/huawei-lpv2（Python LPv2 实现，MIT；Wiki 首页）：https://github.com/zyv/huawei-lpv2
- [R42] GitHub Wiki — huawei-lpv2 Wire protocol：https://github.com/zyv/huawei-lpv2/wiki/Wire-protocol
- [R43] GitHub Wiki — huawei-lpv2 Communication Protocol：https://github.com/zyv/huawei-lpv2/wiki/Communication-Protocol
- [R44] GitHub Wiki — huawei-lpv2 Service: DeviceConfig：https://github.com/zyv/huawei-lpv2/wiki/Service:-DeviceConfig
- [R45] GitHub Wiki — huawei-lpv2 Service: Fitness：https://github.com/zyv/huawei-lpv2/wiki/Service:-Fitness
- [R46] GitHub — psolyca/huawei-lpv2（fork/实现）：https://github.com/psolyca/huawei-lpv2
- [R47] GitHub Gist — psolyca：Honor Band 4 / Huawei LPv2/LPv3 reverse-engineering notes：https://gist.github.com/psolyca/68fdfee0960737c1234f8d7f7a6c143a
- [R48] Stack Overflow — How to read a BMP packet from Huawei Watch GT-DEE by gatttool（GT-DEE GATT 转录）：https://stackoverflow.com/questions/64659988/how-to-read-a-bmp-packet-from-huawei-watch-gt-dee-by-gatttool
- [R49] Codeberg — Gadgetbridge issue #6199（HarmonyOS 6.1 无法安装 .hwt 表盘）：https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/6199
- [R50] GitHub — burak4arslan/huawei-watch-sideload-ios（GT3 SE 实测、协议/签名说明）：https://github.com/burak4arslan/huawei-watch-sideload-ios
- [R51] GitHub — huawei-watch-sideload-ios `docs/DEVELOPMENT.md`（HiChain/AES-GCM、0x28/0x2A 等协议细节）：https://github.com/burak4arslan/huawei-watch-sideload-ios/blob/main/docs/DEVELOPMENT.md
- [R52] GitHub — cnoim/ltn_b19_1_0_13_20（GT2 1.0.13.20 完整包仓库）：https://github.com/cnoim/ltn_b19_1_0_13_20
- [R53] GitHub — cnoim/ltn_b19_1_0_13_20 release `full`（filelist.xml、changelog.xml、.bin.apk）：https://github.com/cnoim/ltn_b19_1_0_13_20/releases/tag/full
- [R54] GitHub — Sagiroth/opengt（第一代 Watch GT 开源伴随研究）：https://github.com/Sagiroth/opengt
- [R55] GitHub — opengt `research/ftn-b19-custom-firmware-gap-analysis.md`（GT1 固件缺口分析、Gadgetbridge OTA/解析事实）：https://github.com/Sagiroth/opengt/blob/main/research/ftn-b19-custom-firmware-gap-analysis.md
- [R56] GitHub — opengt `research/ftn-b19-firmware-sources-and-ota-server.md`（Huawei Health APK 静态分析、OTA 端点、GT2 `.bin.apk` 头部分析）：https://github.com/Sagiroth/opengt/blob/main/research/ftn-b19-firmware-sources-and-ota-server.md
- [R57] GitHub — opengt `research/huawei-uuid-protocol.md`（FE86/FE01/FE02/FE03/FE04/3802/4A02、Gadgetbridge 握手分支）：https://github.com/Sagiroth/opengt/blob/main/research/huawei-uuid-protocol.md
- [R58] XDA Forums — Huawei Watch GT firmware dump, mods and flashing：https://xdaforums.com/t/huawei-watch-gt-firmware-dump-mods-and-flashing.4350685
- [R59] GitHub — AsteroidOS/asteroid issue #121 “Add support for Huawei Watch GT”（GT/GT2 无 Linux 硬件条件讨论）：https://github.com/AsteroidOS/asteroid/issues/121
- [R60] Huawei PSIRT — Security Advisory：Improper Authorization Vulnerability in Huawei Watches（CVE-2018-7926，Huawei Watch 2）：https://www.huawei.com/en/psirt/security-advisories/2018/huawei-sa-20181031-01-watch-en

**表盘格式与工具**

- [R61] GitHub — Silenttttttt/hwt-gt2e（GT2e 表盘工具与推送）：https://github.com/Silenttttttt/hwt-gt2e
- [R62] GitHub — hwt-gt2e `docs/WATCHFACE_RESEARCH.md`（.hwt 二进制格式、渲染/限制/GT2e 实测）：https://github.com/Silenttttttt/hwt-gt2e/blob/main/docs/WATCHFACE_RESEARCH.md
- [R63] GitHub — 404foundOwO/huawei-watchface-editor（浏览器表盘编辑器）：https://github.com/404foundOwO/huawei-watchface-editor
- [R64] GitHub — 404foundOwO/huawei-watchface-editor `FORMAT.md`（格式、value codes、屏幕代号表）：https://github.com/404foundOwO/huawei-watchface-editor/blob/main/FORMAT.md
- [R65] GitHub — daiyuxiang520/band9-watchface-generator `FORMAT.md`（HWHD07 表盘载荷格式与自检）：https://github.com/daiyuxiang520/band9-watchface-generator/blob/main/FORMAT.md
- [R66] GitHub — BlackHatDevX/Huawei-Watchface-Extractor-Python：https://github.com/BlackHatDevX/Huawei-Watchface-Extractor-Python
- [R67] GitHub — jgreffe/HuaweiWatchfaceExtractor：https://github.com/jgreffe/HuaweiWatchfaceExtractor
- [R68] GitHub — wyjstar/hwt_unpacker：https://github.com/wyjstar/hwt_unpacker
- [R69] GitHub — NanoGolum/HuaweiWatchfaceRepacker：https://github.com/NanoGolum/HuaweiWatchfaceRepacker
- [R70] GitHub — Apiratchai/stia-hwt-packer：https://github.com/Apiratchai/stia-hwt-packer
- [R71] GitHub — leeorichi/huawei-watch-face-maker：https://github.com/leeorichi/huawei-watch-face-maker
- [R72] GitHub — Escosis/WristMirror（Android 表盘管理与安装）：https://github.com/Escosis/WristMirror
- [R73] FILExt — HWT File Extension（ZIP 结构、themeV2Cipher 统计）：https://filext.com/file-extension/HWT
- [R74] Facemaker — Facemaker User Manual for Huawei：https://facemaker.pt/manual/huawei.html
- [R75] HUAWEI Developers — Downloading Development Tools（Theme Studio / hwtTool）：https://developer.huawei.com/consumer/en/doc/content/themes-design-tools-0000001054531194
- [R76] HUAWEI Developers — Verifications（Theme Studio 资源包/HWT 包大小限制）：https://developer.huawei.com/consumer/en/doc/content/constraints-0000001580893701
- [R77] HUAWEI Developers — Testing a Watch Face on a Device：https://developer.huawei.com/consumer/en/doc/content/watch-face-test-0000001252363479
- [R78] HUAWEI Developers — Watch Face Overview：https://developer.huawei.com/consumer/en/doc/content/watch-face-introduction-0000001566918497
- [R79] 华为开发者联盟论坛 — Watch GT2 表盘设计（GT2 与 GT1 使用同一表盘设计工具）：https://developer.huawei.com/consumer/cn/forum/topic/41600965

**固件/逆向工具与跨领域**

- [R80] GitHub — ReFirmLabs/binwalk（固件解包/熵分析）：https://github.com/ReFirmLabs/binwalk
- [R81] unblob — 固件解包工具与文档：https://unblob.org/
- [R82] GitHub — NationalSecurityAgency/ghidra：https://github.com/NationalSecurityAgency/ghidra
- [R83] OpenOCD — Open On-Chip Debugger：https://openocd.org/
- [R84] flashrom — 通用 Flash 读写工具：https://www.flashrom.org/
- [R85] Black Magic Probe — 开源 ARM Cortex-M SWD/JTAG 调试探针：https://black-magic.org/
- [R86] Arm Developer — Armv7-M Architecture Reference Manual：https://developer.arm.com/documentation/ihi0031/latest/
- [R87] SySS Tech Blog — Firmware Analysis of the COROS PACE 3：https://blog.syss.com/posts/coros-firmware-analysis
- [R88] AnvilSecure — Compromising Garmin's Sport Watches: A Deep Dive into GarminOS and its MonkeyC VM：https://www.anvilsecure.com/blog/compromising-garmins-sport-watches-a-deep-dive-into-garminos-and-its-monkeyc-virtual-machine.html
- [R89] Herbert Oppmann / memotech.franken.de — Garmin GCD Firmware Update File Format：https://www.memotech.franken.de/FileFormats/Garmin_GCD_Format.pdf
- [R90] GitHub — theodorebeaupre-prog/garmin-gcd-toolkit：https://github.com/theodorebeaupre-prog/garmin-gcd-toolkit
- [R91] Garmin Developers — Connect IQ Basics / Getting Started（开发者 RSA 4096 签名密钥）：https://developer.garmin.com/connect-iq/connect-iq-basics/getting-started
- [R92] Gadgetbridge — Amazfit Bip Firmware Update（.fw/.res/.ft、安装顺序、变砖案例）：https://gadgetbridge.org/internals/specifics/amazfit-bip
- [R93] Gadgetbridge — Huami/Xiaomi server pairing（auth key 获取与失效规则）：https://gadgetbridge.org/basics/pairing/huami-xiaomi-server/
- [R94] PINE64 — Reprogramming the PineTime（SWD、解锁、OpenOCD/J-Link）：https://pine64.org/documentation/PineTime/Software/Reprogramming
- [R95] InfiniTime — SWD flashing 文档：https://github.com/InfiniTimeOrg/InfiniTime/blob/main/doc/SWD.md
- [R96] GitHub — InfiniTimeOrg/pinetime-mcuboot-bootloader（MCUBoot、回退、recovery）：https://github.com/InfiniTimeOrg/pinetime-mcuboot-bootloader
- [R97] Android Developers — Debug Wear OS over Wi-Fi：https://developer.android.com/training/wearables/get-started/debug-wifi
- [R98] GitHub — TheLastGimbus/FreeBuddy（华为耳机开源替代 App）：https://github.com/TheLastGimbus/FreeBuddy
- [R99] Codeberg — Gadgetbridge issue #3890（维护者：GT2 为 bluetooth classic device；评论链接 coordinator 源码）：https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/3890
- [R100] Codeberg — Gadgetbridge `HuaweiWatchGT2Coordinator.java`（`extends HuaweiBRCoordinator`）：https://codeberg.org/Freeyourgadget/Gadgetbridge/src/branch/master/app/src/main/java/nodomain/freeyourgadget/gadgetbridge/devices/huawei/huaweiwatchgt2/HuaweiWatchGT2Coordinator.java
- [R101] GitHub — `01luyicheng/huawei-gt2`（GT2 Linux 客户端；README 称 RFCOMM + SDP UUID `82FF3820-8411-400C-B85A-55BDB32CF060`，自述未真机验证）：https://github.com/01luyicheng/huawei-gt2
- [R102] Codeberg — Gadgetbridge `HuaweiBRCoordinator.java`（`ConnectionType.BT_CLASSIC`、`HuaweiBRSupport`）：https://codeberg.org/Freeyourgadget/Gadgetbridge/src/branch/master/app/src/main/java/nodomain/freeyourgadget/gadgetbridge/devices/huawei/HuaweiBRCoordinator.java

---

## 搜索记录

**调研日期**：2026-12-15
**搜索/访问渠道**：General web search（Brave/Google 等聚合结果）、GitHub（仓库页/API/release 文件）、Codeberg、Gitee、GitHub Wiki、XDA Forums、Reddit、iFixit、SBA Research（PDF）、media.ccc.de、Gadgetbridge 官方文档、HUAWEI Developers 文档、华为消费者支持/花粉俱乐部、华为 PSIRT、eWiseTech/OFweek/EEWorld、TechInsights、GSMArena、Notebookcheck、The Verge、Wareable、Huawei Central、HUAWEI.blog、Stack Overflow、FILExt、Facemaker、PINE64/InfiniTime 文档、Android Developers、Garmin Developers、SySS 博客、AnvilSecure 博客、memotech.franken.de、STMicroelectronics 官网（datasheet/应用笔记）、Wikipedia。

**主要关键词（中/英）**：

- 设备与系统：`Huawei Watch GT2 LTN-B19 Kirin A1 LiteOS firmware`、`Kirin A1 Hi1132 Cortex-M7 Cortex-M4 watchdog`、`Huawei Watch GT 2 teardown STM32L4R9 Hi1132`、`华为 WATCH GT2 拆解 STM32L4R9 Hi1132`、`Huawei Watch GT 2 specs 4GB 32MB RAM`、`Huawei LiteOS open source kernel`、`LiteOS SDK for Huawei Watch GT`、`Huawei Watch GT2 11.2.15.10 固件 第三方应用`、`Huawei Watch GT2 secure boot firmware signature`。
- 协议与 App：`Huawei Health BLE protocol reverse engineering`、`Huawei Health Android app reverse engineering easterhegg`、`Huawei Link Protocol v2 TLV CRC`、`Huawei FE86 FE01 FE02 GATT`、`Gadgetbridge Huawei Watch GT 2 support`、`Gadgetbridge Huawei pairing auth key`、`huawei-lpv2 wiki`、`Huawei watch GT-DEE gatttool`、`Huawei Watch GT2 bluetooth classic RFCOMM SDP`、`Gadgetbridge HuaweiWatchGT2Coordinator HuaweiBRCoordinator`（复核阶段补充）。
- 表盘：`.hwt watch face format Huawei`、`com.huawei.watchface protobuf`、`hwt-gt2e`、`huawei watchface editor GT2`、`band9-watchface-generator FORMAT`、`Huawei Theme Studio verification 454x454`、`HWT themeV2Cipher`、`Huawei watchface signature HarmonyOS 6.1`、`WristMirror HWT`。
- 固件/工具：`Huawei Watch GT 2 firmware package filelist.xml bin.apk`、`Latona_mcu_bt_dsp_app`、`cnoim ltn_b19_1_0_13_20`、`Huawei Health checkEx.action hicloud`、`Huawei Watch GT firmware dump SWD UART`、`binwalk Ghidra ARM Cortex-M firmware analysis`、`OpenOCD SWD probe`、`STM32L4R9 readout protection`、`eMMC in-system read`、`SySS COROS PACE 3 firmware analysis`、`Garmin GCD format reverse engineering`。
- 跨领域：`PineTime InfiniTime SWD MCUboot recovery`、`Amazfit Bip firmware Gadgetbridge`、`Mi Band auth key Gadgetbridge`、`Garmin Connect IQ signing GCD`、`Wear OS wireless ADB debugging`、`FreeBuds 3 Kirin A1 reverse engineering FreeBuddy`、`Huawei Watch GT opengt FTN-B19`。

**未使用/未做的事项**：

- 未登录任何论坛/网盘/镜像站（如需要账号的固件站点）；未下载 180MB 级 `.bin.apk` 固件文件；未连接实机、未抓取真实设备蓝牙流量；未执行任何刷机、拆机或硬件操作；未使用任何账号、Cookie、Token 或密钥。

---

## 未解问题与验证方法

> 按“对项目推进的阻塞程度”排序；每条给出可在不损坏设备前提下推进的验证路径。

1. **GT2 46 mm（LTN-B19）的实际固件版本与分支是什么？**
   - 未知点：机主设备当前是 1.0.x、11.0.x 还是 11.2.x，地区/渠道；是否存在 11.2.15.10 之后的更新。
   - 验证：手表端“设置 > 系统菜单 > 软件更新”查看当前版本；手机端运动健康 > 设备 > 固件更新页面记录版本/更新说明；记录手机系统与 App 版本。无需提交账号/设备 ID。

2. **GT2 当前固件是否仍接受自制平文 `.hwt`？**
   - 未知点：11.x 是否引入新表盘授权/摘要校验；`.hwt` 是否需 `hashCode`/`ability.xml`；GT2 46 mm 的 AOD/尺寸限制。
   - 验证：离线用 HWHD02 模板构造最小测试表盘（小图/纯色背景）→ 备份当前表盘列表 → 经 Gadgetbridge 或 WristMirror 安装 → 手表端确认显示与切换；失败时记录错误码/日志（脱敏）。切勿一次测试复杂/大尺寸照片。

3. **GT2 的 LPv2 认证/加密分支是什么？**
   - 未知点：普通模式 vs HiChain/HiChain Lite；是否必须关闭 Gadgetbridge 的 Encryption；AES-CBC/GCM 的选择；首次认证确认流程。
   - 验证：用 Gadgetbridge 正常配对并抓 Android HCI snoop；在 Gadgetbridge 设备设置中查看/切换加密选项并记录连接结果；对比握手包 Service 1/Command 1 响应中的 auth version 与后续命令（1/19、1/15、1/14 或 HiChain 命令）。不要公开包含密钥/账号的完整日志。

4. **GT2 `.bin.apk` 的完整容器格式、压缩算法、组件表与签名校验是什么？**
   - 未知点：组件表之后的压缩格式、是否包含签名/证书、组件与 STM32L4R9/Hi1132 的对应关系、如何验证设备端是否强制验签。
   - 验证：离线解析 1.0.13.20 包的头部与组件表（本项目脚本），对载荷做熵/魔数/签名扫描；若机主能合法保存一次当前官方更新包，对比新旧版本组件表与哈希；**只做离线分析，不向手表发送修改包**。

5. **GT2 启动链是否启用安全启动/签名？调试口是否开放？**
   - 未知点：STM32L4R9 的 RDP/WRP/PCROP 选项状态、系统 bootloader 是否可用、测试点/引脚；Hi1132 调试口；启动验签算法与防回滚。
   - 验证：仅用备用机做非破坏性检查——拆机拍照记录主板/测试点，确认芯片型号；用调试器只读尝试读取 STM32 IDCODE/option bytes（不执行 unlock/erase）；若读出 RDP 状态再评估后续。未经完整备份与恢复方案不做写入实验。

6. **GT2 是否支持 OpenGT 式“表盘数据槽更新/天气字段绑定”？**
   - 未知点：GT2 表盘 protobuf 是否暴露天气/健康数值槽，Gadgetbridge 的 Huawei 天气实现是否向 GT2 写入；是否能在不重装表盘的情况下刷新数值。
   - 验证：解析一个带天气/步数/心率的官方 GT2 `.hwt` 的 protobuf 字段；用 Gadgetbridge weather 集成或抓包观察写入命令；构造仅修改绑定值/显示区域的探针表盘，在机主同意下测试。

7. **GT2 11.x 的应用市场/第三方应用安装机制是否可研究？**
   - 未知点：GT2 的“应用”是何种包格式/运行环境（LiteOS 轻应用？Web/JS？），是否使用与 GT3 相同的 OpenHarmony lite signing/UDID profile；海外/非中国区是否完全不可用。
   - 验证：在支持地区/版本上记录华为应用市场入口与安装的应用名/来源；抓 App 安装期间的 LPv2 文件传输（若可）；静态分析 Huawei Health 中 GT2 的应用安装逻辑。注意不绕过签名/授权，不安装来源不明的应用。

8. **GT2 固件能否通过官方/公开途径获取当前 11.x 完整包并验证哈希？**
   - 未知点：11.x 包是否仍采用 `Latona_mcu_bt_dsp_app_*.bin.apk` 与外层 `filelist.xml`；是否有公开镜像与来源校验。
   - 验证：机主在官方 Health 触发更新前保存 App 存储中的下载包（不安装/不修改），记录文件树与哈希；与 opengt/cnoim 的 1.0.13.20 结构做离线对比。原始包仅存 `local/`。

9. **LTN-B19 的精确主板 BOM 是什么？**
   - 未知点：是否与 DAN-B19/GT2 Pro 一样为 STM32L4R9ZI + Hi1132GFCV110；RAM/Flash/eMMC 型号；是否有测试点/调试口。
   - 验证：查阅 FCC 内部照片（若有对应 FCC ID 的公开照片）、公开拆解或机主拆机微距照片；以主板丝印/芯片印记为准，不凭型号名推断。

10. **Huawei Health 新版 App 对 GT2 的 OTA/表盘逻辑是否变化？**
    - 未知点：新版本 Health 的 GRS 配置、认证表盘签名、文件传输服务版本、加密开关；旧版 APK 分析结论（16.1.5.320）的时效性。
    - 验证：对比机主手机上 Huawei Health 版本号与公开 APK 版本；静态分析新版 APK 中相关类/字符串，或在授权抓包中观察命令差异；所有分析记录版本与哈希，不登录账号。

---

## 机主可做的实机确认清单

> 只涉及协议/固件版本相关、非破坏性或可回退操作；**不要在任何截图/日志/提交中包含 SN、IMEI、MAC/蓝牙地址、华为账号 ID、密钥、Token、Cookie 或私有 IP**。原始日志保存在本机 `local/`，公开仓库只写脱敏后的结论。操作前确保手表电量充足并记录当前状态。

### A. 版本与设备信息（手机端 + 手表端）

- [ ] **手表端**：进入 `设置 > 系统菜单 > 软件更新`（或 GT2 对应路径），记录当前固件版本号与界面提示（不点击升级）；记录设备型号/系列在系统信息页的展示（只记型号系列，不记 SN）。
- [ ] **手表端**：进入 `设置 > 关于`/系统信息（若存在），记录屏幕分辨率/型号代码等公开信息；不要记录序列号、蓝牙地址。
- [ ] **手机端**：打开华为运动健康 > 设备 > 设备详情，查看“固件更新”页面的当前版本与可更新版本（不升级）；记录手机系统版本（Android/HarmonyOS/iOS）与运动健康 App 版本号。
- [ ] **手表端**：确认“设置”中是否有“应用市场/应用”入口（以及是否需要中国区账号/特定版本）；只记录“有/无”，不登录分享账号。

### B. 表盘与格式确认（手机端 + 手表端）

- [ ] **手机端（不改文件）**：从运动健康已下载/自带的 GT2 官方表盘中取一个 `.hwt`（或让机主从本地已有表盘文件中提供一个），用 `unzip -l` 查看条目，并读取 `description.xml` 的 `<screen>` 值，确认 LTN-B19（46 mm）是否为 **HWHD02**。不要上传官方表盘文件到仓库。
- [ ] **手表端**：记录当前使用表盘与已安装表盘列表数量（用于测试后恢复）；确认手表 AOD 开关当前状态。
- [ ] **手机端 + 手表端（可选、低风险）**：使用 Gadgetbridge 或 WristMirror 安装一个**自制的最小测试表盘**（纯色/小图、HWHD02），观察是否显示、切换界面缩略图是否正常；记录成功/失败与错误提示（不记录蓝牙地址）。测试后切回原表盘。若使用 Gadgetbridge，记录所用版本号与是否需要关闭 Encryption。
- [ ] **手机端**：若使用 Gadgetbridge 配对，记录配对方式（无官方 App 配对 / 官方 App 已配对后重配 / 关闭加密）与结果；不要记录账号 ID/auth key；如是第一次连接，确认手表端是否弹出配对确认。

### C. 协议观察（经典蓝牙 BR/EDR 优先；手机端只读/被动抓包）

- [ ] **手机端（可选）**：用 nRF Connect 只读查看手表 BLE 广播/服务（**不写入任何特征**），记录是否存在 FE86/FE01/FE02/FE03/FE04/3802/4A02 与 Manufacturer/Model 等公开字段；GT2 预期主数据通道不在 BLE GATT，此步只为核实并排除误判；不记录蓝牙 MAC/地址。
- [ ] **手机端**：在 Android 开发者选项中开启“蓝牙 HCI 信息收集日志”，用**官方运动健康**正常做一次“同步/查看设备/打开表盘页面”操作，然后导出 `btsnoop_hci.log` 到本机 `local/`（不要直接提交）；确认日志中出现 GT2 的经典蓝牙 SDP/`82FF3820-8411-400C-B85A-55BDB32CF060`（若可见）、RFCOMM 连接与 LPv2 帧头 `5A`（BLE 路径的 FE86/FE01/FE02 交互不是 GT2 主通道的预期证据）。
- [ ] **手机端（可选）**：用 Gadgetbridge 连接后，在设备调试/日志页面或 `adb logcat` 中记录握手阶段（LinkParams/Auth/BondParams/Bond 或 HiChain）是否出现、使用的协议/加密选项；导出前先脱敏（删除 MAC、SN、账号、密钥、设备 UUID）。
- [ ] **手机端**：观察一次官方表盘安装/切换或天气同步时是否有新的特征/命令出现（只记录命令号/服务号/长度等骨架，不记录个人数据内容）；如抓包中出现账号/健康数据，先脱敏再分析。

### D. 固件更新包观察（仅保存，不安装/不修改）

- [ ] **手机端（可选，务必先备份）**：如果机主本来就要升级，升级前查看手机存储中运动健康下载的更新包位置（可能需要文件管理器/ADB，仅自用设备），将 `filelist.xml`、`changelog.xml` 与 `*.bin.apk` 原样复制到本机 `local/` 保存，记录版本、字节数、MD5/SHA-256 与来源；**不要修改包，不要重放，不要公开分发包文件**。若不方便或不想升级，可跳过此项。
- [ ] **手表端**：如已升级，记录升级前后版本号与是否支持回退（官方不支持回退，切勿尝试降级）；如未升级，保持现状即可。

### E. 安全与备份前置（任何写入型实验前）

- [ ] 确认机主明确同意；确认操作对象是**备用/可牺牲设备**还是主用设备（主用设备只做 A–D 的只读/正常操作）。
- [ ] 记下当前表盘、闹钟、通知设置等可恢复项；确认手表已充电；确认知道如何通过官方 Health 恢复或重置设备。
- [ ] 不上传任何含个人标识的原始文件；提交到 `notes/`/`data/` 前用脱敏检查（SN/MAC/账号/密钥/设备 UUID/私有 IP）。
