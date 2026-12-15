# 华为 Watch GT 2 / GT2-70C（LTN-B19）社区破解调研笔记

> 调研日期：2026-12-15。范围：GT 2 46mm（LTN-B19）及其同系列（42mm DAN-B19、GT 2e HCT-B19、GT 2 Pro VID-B19）、GT 1、Honor MagicWatch 2 与 Kirin A1 设备的公开资料。
>
> 方法：公开网页检索、GitHub/Codeberg 仓库与 release 元数据查询。全程未登录站点、未使用凭据、未下载固件或工具、未实机操作。可信度标记：`[已核实]` 指官方文档、源码或可交叉验证的一手材料；`[社区报告]` 指论坛/博客/仓库作者自述，未独立复现；`[推断]` 指基于已有材料的工程判断；`[未知]` 指没有可靠公开答案。4PDA 直接访问触发反机器人验证，相关条目来自搜索索引摘要与可见页面片段。

## 0. 结论摘要

> **机主实机确认（2026-12-15 晚更新）**：型号 LTN-B19、外观/配件确认；MAC 末 3 位十六进制 `70C` 证实 “GT2-70C” 为蓝牙名后缀；系统无 NFC 入口（推测无 NFC）；手机端 App 已卸载，依赖华为运动健康/Gadgetbridge 的步骤暂缓；机主已授权在非主力设备上拆机与二次开发（非商用/非售卖纯研究，接受数据丢失风险）。详见 `data/device-verification.md`。


- **LTN-B19 是 Watch GT 2 46mm**，1.39 英寸 454×454 圆屏，4 GB 存储，32 MB RAM；42mm DAN-B19 为 390×390、16 MB RAM，两者不可互刷表盘或固件。[S5][S59]
- **硬件是双芯片**：TechInsights 的 GT 2（DAN-B19）与 GT 2 Pro（VID-B19）拆解都标出 STMicroelectronics **STM32L4R9**（应用处理/MCU）和 HiSilicon **Hi1132（Kirin A1）**（蓝牙 5.1 SoC）。Kirin A1 不能当作主应用处理器来寻找 boot ROM 或 TEE 漏洞。[S1][S2][S3][S4]
- **LTN-B19 没有公开可复现的 root、越狱、bootloader 解锁、自定义固件或救砖工具。** 公开社区实际做成的主要是：`.hwt` 表盘制作/替换、Gadgetbridge 替代客户端、LPv2 协议研究，以及官方受限的 Lite Wearable JS 应用（HAP）路线。[S6][S10][S20][S36][S53]
- **GT 2 走经典蓝牙（BR/EDR，RFCOMM）连接，不走 BLE GATT**。Gadgetbridge 维护者在 issue #3890 明确写明 “Huawei Watch GT2 is a bluetooth classic device”。[S7] 01luyicheng 的 GT 2 Linux 客户端也记录 SDP 服务 `82FF3820-8411-400C-B85A-55BDB32CF060` 与 RFCOMM 传输，但该项目自述未完成真机验证。[S20][S21]
- **固件本身未公开**：Gadgetbridge 贡献者称华为固件使用华为私钥签名，且没有稳定公开的固件获取工具。[S10] 目前唯一找到的公开 LTN-B19 全量包候选是 GitHub `cnoim/ltn_b19_1_0_13_20` 的 `1.0.13.20` release（`Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk`，180,205,441 字节），仓库仅 1 次提交、无许可证、README 与 About 存在型号笔误；来源可信度低，仅适合离线静态分析，不能作为刷机依据。[S32][S33][S35]
- **表盘有变砖/锁死记录**：同系列 GT 2e 使用 Termoe 模板后系统冻结，作者明确标注 “do not use”；GT/GT2 帖中也有人报告屏幕全黑、按键无响应，靠长按上键 15–20 秒多次重启回到预装表盘后恢复出厂。[S23][S43]
- **旧版“改版华为运动健康 + 太极/Xposed”路线已过时且供应链风险高**：需要中国区华为账号、旧版 Beta Health、非华为手机；2026 年流传的改版 APK 被发现用 LSPatch 注入未知 Xposed 模块（约 2.3 MB），保留原签名，运行在持有华为账号和健康数据的 App 内，社区研究者建议不要安装。[S28][S62][S63][S64][S65]
- **官方 Lite Wearable 应用是唯一有门路的“自定义代码”路径，但限制多**：GT 2 属 API 5，GT 2 Pro 属 API 6；只支持 JS；开发依赖 HarmonyOS NEXT 之前的华为手机、运动健康、应用调测助手、设备 UDID 注册与手动签名；LTN-B19 还需固件带应用市场/HAP 安装能力，目前明确证据只覆盖中国大陆版固件（11.2.15.10 起）。[S52][S53][S54][S75][S78]
- **常见混淆**：第一代华为 Watch（`sturgeon`，Android Wear）的 fastboot/TWRP/root 教程不适用于 GT/GT2；GT 1（FTN-B19）没有已知 Kirin A1，且其 BLE GATT 路径与 GT 2 的 RFCOMM 路径不同；HiSilicon DVR/NVR 的 telnet 漏洞属于不同产品固件，不能迁移到手表。[S36][S37][S71][S80][S81]

## 1. 设备与平台基线

| 型号 | 市场名 | 屏幕 | 平台/内存 | 备注与出处 |
|---|---|---|---|---|
| LTN-B19 | Watch GT 2 46mm（Sport/Classic/Elite） | 454×454 AMOLED | STM32L4R9 + Hi1132；32 MB RAM，4 GB 存储；LiteOS | 本项目目标；应用处理器为 STM32，Hi1132 为蓝牙/音频侧 [S1][S2][S5] |
| DAN-B19 | Watch GT 2 42mm | 390×390 AMOLED | STM32L4R9ZI + Hi1132GFCV110；16 MB RAM，4 GB 存储 | 固件与 46mm 分开发布，表盘分辨率不同 [S1][S5] |
| HCT-B19 | Watch GT 2e | 454×454 | LiteOS；与 GT 2 同代 HWT 表盘生态 | 第三方表盘工具多以其为测试对象；海外版无应用市场 [S22][S23][S59] |
| VID-B19 | Watch GT 2 Pro | 454×454 | STM32L4R9ZI + Hi1132；Lite Wearable API 6 | 首个支持海外第三方 Fitify 应用、国内可装 HAP 的型号 [S2][S53][S76] |
| FTN-B19 | Watch GT（第一代） | 454×454 | STM32L4R9（公开拆解未列 Hi1132） | 代号 Fortuna；BLE FE86/FE01/FE02，社区研究项目 OpenGT [S34][S35][S36][S37] |
| MNS-B19 | Honor MagicWatch 2 | 42/46mm | 与 GT 2 同代 Kirin A1 平台 | 共用 HWT 表盘；Gadgetbridge 0.79 起支持 [S73][S74][S85] |

### 1.1 对破解路线影响最大的四点

1. **应用处理器是 STM32L4R9，蓝牙侧是 Hi1132。** 固件包文件名 `Latona_mcu_bt_dsp_app_<version>.bin.apk` 与 `Latona` 代号、以及包内分别列出的 MCU/BT/DSP/APP 子版本（如 `2.0.0.29`、`2.0.0.18`、`2.6.194` 等）一致地指向“MCU + 蓝牙 + DSP + 应用”的多组件结构。[S35] 目前没有公开资料说明主应用到底跑在 STM32 内部 Flash、外挂存储还是两者分工。[S36]
2. **GT 2 的 RFCOMM 链路意味着协议分析应抓经典蓝牙，不应只抓 BLE。** Gadgetbridge 的 Huawei 支持同时有 BR 与 LE 两套基类，GT 2 走 BR（`HuaweiBRCoordinator` / `HuaweiBRSupport`）。[S7][S14] 对 GT 1 的 BLE GATT 观察不能直接套用到 LTN-B19。[S37]
3. **老固件与新固件的认证/加密行为有差异。** 固件 `1.0.11.38` 的 GT 2 在 Gadgetbridge 出现过连接失败，维护者判断为认证算法或加密不匹配，后来在开发者设置增加关闭 Encryption 的开关；官方文档也把该固件列为已知问题来源。[S6][S8]
4. **公开固件的“完整性校验”不等于“可信来源”。** `filelist.xml` 中的 MD5 只能证明文件与清单一致；签名验证链对 LTN-B19 没有公开细节。[S10][S35]

## 2. 现有破解路线盘点

| 路线 | 能做什么 | 不能做什么 | 前置条件 | 主要风险 | 维护状态与出处 |
|---|---|---|---|---|---|
| A. `.hwt` 表盘安装/自制 | 用官方 Theme Studio 或开源脚本生成/替换表盘；Gadgetbridge 直接安装 `.hwt`；支持图片背景、数字字体、组件绑定 | 不能借此运行任意原生代码；开源工具只覆盖模板替换或部分布局字段，不能任意改所有交互/AOD | 兼容的 454×454 `.hwt`；已配对客户端；表盘编码尺寸不超限 | 错误/超大/模板不匹配的表盘会导致黑屏、卡死、触摸或蓝牙失效；需要强重启或恢复出厂 | 活跃：Gadgetbridge、`hwt-gt2e`、`huawei-hwt-from-scratch` 均近期更新；GT 2 上的逐一验证仍缺 [S6][S22][S28][S50] |
| B. `.hwt` 解包/重打包/改图 | 从现有 `.hwt` 提取 PNG/BMP、看头/FAT/图片表、替换同尺寸图片、改名称文字（借助原工程 `.hfm` 或工具） | 不能恢复作者工程文件；多数工具只能改图，不能新增控件/逻辑；不同模板的 proto 结构差异会失败 | Windows 或 Python 环境；已知可用的源表盘；保持图片尺寸/alpha | 改坏的包安装后可能冻结；重新分发他人表盘涉及版权 | 工具多年零散维护；多数无许可证、未在 LTN-B19 验证 [S23][S24][S25][S27][S45] |
| C. 替代客户端与协议库 | Gadgetbridge 提供配对、通知、活动/健康同步、天气、表盘/固件文件安装；`huawei-lpv2` 可离线解析 LPv2 帧、TLV、认证与设备配置；Linux 客户端尝试直接 RFCOMM 控制 | Gadgetbridge 不能改固件或解锁隐藏功能；不提供 aGPS 更新；部分运动数据/重连仍有 bug；`huawei-lpv2` 以 BLE 手环为主，不能直接连 GT 2 BR | 新版本 Gadgetbridge；GT 2 固件版本记录；老固件可能需关闭 Encryption；Linux 客户端需 16 字节连接密钥 | 切回官方 Health 时 auth key 不匹配会要求恢复出厂；自动重连失败导致长时间不同步；日志泄露账号 ID/密钥 | Gadgetbridge 活跃（2026.11.1）；`huawei-lpv2` 停更于 2022–2023；GT 2 Linux 客户端为新项目未真机验证 [S6][S7][S8][S12][S15][S17][S18][S20] |
| D. 改版 Health + 太极/Xposed 侧载 | 在旧版华为 Health 上解锁“添加表盘”入口；太极模块可一次装入多张自定义表盘 | 只适用于旧版 Health/旧 Android；不能运行任意代码；华为手机通常不行；新版系统上入口/模块失效 | 非华为 Android 手机、旧版 Health APK、中国区华为 ID、HMS/太极/MultipleFaces 模块 | 非官方 APK 供应链风险；账号/健康数据暴露；太极或 Xposed 导致手机 bootloop；版本更新后失效 | 历史路线，教程多停在 2020–2022；2026 年改版 APK 已发现未知 Xposed 模块，不建议使用 [S28][S62][S63][S64][S65] |
| E. OTA/固件包获取与静态分析 | 获取全量/增量包候选；解包外层 ZIP、读 `filelist.xml`；分析 `.bin.apk` 头、组件表与子版本；为后续研究建立哈希清单 | 不能据此直接生成可刷自定义固件；无法证明包为官方原包或未被篡改；不能保证被手表接受 | 合法来源的固件包；隔离环境；完整哈希记录；OTA 抓取需自有账号与设备并遵守服务条款 | 假包/错型号包导致刷机变砖；MD5 可被重算，不能防篡改；版权与再分发限制 | 无官方公开下载；社区仅零散镜像；Gadgetbridge 有通用 OTA 安装框架，但公开获取工具缺失 [S10][S32][S35] |
| F. 第三方“线刷/救砖包”与刷机 | 商家宣称提供 `.bin` 线刷/救砖包，需要“特殊模式”刷入 | 未提供刷机工具、进模式方法或成功记录；无法确认包来源与签名；没有公开社区复现 | 商家账号/付费、Windows 工具（常缺失）、“特殊模式” | 极高：错包、假包、断电、电池耗尽都可能永久变砖；拆机或售后是仅剩退路 | 只有商业页面，无独立验证；不应作为研究第一步 [S66][S67][S68][S83] |
| G. root/越狱/自定义固件/移植 | 理论上获得完整控制、改系统功能或移植其他 OS | 无公开 LTN-B19 bootloader 解锁、Recovery、刷写协议、dump、调试口或成功案例；Gadgetbridge 贡献者称固件由华为私钥签名且 CPU 规格/校验链未公开 | 需要先有固件、调试口与可恢复的写入链 | 极高；破坏签名/安全启动后可能无恢复路径 | 无活跃项目；仅零散提问与否定结论 [S10][S36][S42][S44][S71][S80] |
| H. 调试口接入（SWD/JTAG/UART/USB） | 若 STM32 调试口未锁，可只读识别、备份内部 Flash；若 NAND 可读，可拿外部存储镜像 | 目前无公开 LTN-B19 测试点/引脚图；充电触点仅用于充电；XDA 用户称 GT2 只有 2 个触点、无 USB 数据 | 拆机、主板照片、万用表/逻辑分析、牺牲机；需要确认 RDP/WRP 状态 | 破坏防水与排线；静电或短接烧板；RDP1 解除会清空 Flash，RDP2 不可逆 | 无公开进展；GT1 研究也停在“未找到调试口” [S36][S42][S70] |
| I. 官方 Lite Wearable HAP（JS 应用） | 在受支持固件上用 DevEco Studio 写 JS 应用，经调测助手安装到 GT 2；GT 2 理论 API 5 | 不可 root；API 受限（无完整蓝牙等）；GT 2 46mm 的应用市场/安装支持仅见中国大陆版说明；依赖旧华为手机与开发者签名 | HarmonyOS NEXT 前的华为手机、运动健康、应用调测助手、AGC 账号、设备 UDID 注册、手动签名、支持安装应用的固件 | 签名/配置错误导致安装失败；应用数量/内存/页面大小上限；对普通用户门槛高 | 官方路线仍文档化（2026 更新），但旧工具链和手机依赖使其趋于遗留 [S52][S53][S54][S75][S77][S78] |
| J. 动态表盘/数据注入（探索） | GT 1 OpenGT 已用“天气三字段驱动表盘绑定”在真机显示自定义配额数据；GT 2 可用 GB 推送天气/通知，理论上可做无 root 的动态显示 | GT 2 未验证绑定字段与刷新行为；只能复用已有系统数据，不能随意替换任意文字/图形；需要电脑或手机端持续喂数据 | 可写的 `.hwt`、Gadgetbridge 天气/通知、可用的天气数据源；若走 Linux 客户端还要 auth key | 覆盖真实天气显示；协议/字段不匹配导致不刷新；电脑/ADB 链断掉后数据过期 | GT 1 已验证；GT 2 属迁移假设 [S20][S28][S34][S35] |

### 2.1 `.hwt` 表盘格式与安装流程（路线 A/B）

`.hwt` 是 ZIP 包，核心条目包括 `com.huawei.watchface`、`description.xml` 与 `preview/cover.jpg`、`preview/aod.jpg`、`preview/icon_small.jpg`。[S22][S23]

- `description.xml` 包含 `<HwTheme>` 的 `title`、`author`、`designer`、`screen`（屏幕规格码，社区文档中 454×454 常为 `HWHD02`）、`version` 等字段。GT 2 46mm 的现有表盘实际使用哪个 `screen` 码，建议用机主自己的官方 `.hwt` 再确认。[S23][S50]
- `com.huawei.watchface` 是二进制容器：16 字节头（`xmllen`、`maplen`、`binlen` 等）+ proto 布局段 + FAT 图片表 + 8 字节模板相关 marker + 图片体。GT 2e 的格式文档给出 body 为 BGRA + RLE 编码，FAT 每项 8 字节（offset、size）。[S22][S23]
- `hwt-gt2e` 的 builder 用已有表盘作模板，只替换背景图并修补 FAT/头；不从头生成布局。作者报告 GT 2e 的固件编码尺寸上限约 690 KB，并以此做渐进压缩。[S22]
- 官方 Theme Studio 仍提供 GT 系列表盘制作与 `.hwt` 导出；官方指引中的测试流程需要用通过设计师认证的华为开发者账号登录 Beta 版 Health。开源工具则绕过这一测试入口，把 `.hwt` 交给 Gadgetbridge 安装。[S50][S51]
- Gadgetbridge 安装 `.hwt` 的通用路径：手机打开 `.hwt` 时选择 Gadgetbridge 的 “FW/App installer”，或在 App 内选择安装文件，连着手表后点 Install。[S6][S22]
- 旧路线需要中国区华为 ID + 旧版 Health Beta，或改版 Health/太极模块；单次只能保留一张自定义表盘的旧限制存在，太极 MultipleFaces 后可装多张，但具体数量随固件、表盘大小和版本变化，社区教程有 10 张与 30+ 张等不同说法。[S39][S41][S62][S63][S64][S65]

### 2.2 替代客户端与协议实现（路线 C）

- **Gadgetbridge** 对 GT 2 标记为 “Mostly supported”，自 0.78.0 起支持 Huawei Watch GT/GT 2，支持不开官方 App 的初始配对；已有配对想切回 GB 时，可输入华为账号 ID 作为 auth key 避免恢复出厂，但切回官方 Health 后 auth key 失配时通常要恢复出厂。[S6][S12][S13]
- GT 2 是经典蓝牙设备；Gadgetbridge 的设备偏好里对应选项为 “Connect on connection from device”。自动重连存在长期问题，2026 年还有开放 PR 尝试在 BR 传输层自动恢复认证失败/握手卡死，说明该部分仍在演进。[S7][S14]
- 旧固件 `1.0.11.38` 出现过加密不匹配：官方文档建议在设备开发者设置里关闭 Encryption；这解释了“同一客户端在不同固件上可用性不同”。[S6][S8]
- 配对失败还涉及 HiChain Lite 算法：issue #3542 的修复在 2024 年合并并在 GT 2 上由报告者确认，之后 #4941 又暴露老固件差异。[S8][S9]
- 功能边界：Gadgetbridge 的华为通用说明列出设置、通知、音乐、天气、表盘上传、基础固件更新等，但具体到 GT 2 各固件并不全支持；已知 TruSleep 仅实现起止时间、运动同步曾报异常、aGPS 不更新。[S6][S10][S16]
- `zyv/huawei-lpv2` 是纯 Python 的 LPv2 实现，文档覆盖 FE86/FE01/FE02、握手 `1/1 → 1/19 → 1/15 → 1/14`、TLV 与加密；它针对 BLE 手环，适合当作帧/TLV/服务定义参考，不能直接原样连 GT 2 的 RFCOMM 链路。[S17][S19][S21]
- `01luyicheng/huawei-gt2` 将 LPv2 搬到 Linux RFCOMM，提供 Mock、159 个离线测试、设备信息/电量/时间/运动/天气服务代码。README 自述“手表尚未接入真机”，但开头又写“2026-11-30 调机后确认 GT 2 走 RFCOMM”，项目内部表述不一致；其传输结论与 Gadgetbridge 维护者、SDP UUID 说法可以互相印证，客户端本身成熟度低，且需要机主手工提供 16 字节密钥。[S20][S21]

### 2.3 旧版改版 Health/太极路线（路线 D）

这条路线在 2019–2022 年是社区安装自定义表盘的主流方法：准备非华为 Android 手机与旧版 Health，使用中国区华为 ID 或改版 APK/Hook 解锁“添加表盘”入口；太极 + MultipleFaces 模块可绕过单表盘限制。[S39][S41][S62][S63][S64][S65]

当前不建议复现：

1. 依赖的 Health 10.x/11.x、太极、旧版 HMS 都属于停止维护的软件组合，教程作者也注明“非华为手机”“不能更新”，并常遇到“添加表盘”入口消失。[S63][S64]
2. 授权与数据风险高。改版 APK 运行在持有华为账号与健康数据的同一进程空间，无法从公开渠道验证其改动。
3. 2026-11-28 有社区研究者检查流传的改版 Health APK，确认它是 LSPatch 重打包，内嵌未知 Xposed 模块（约 2.3 MB），并保留华为原始签名以通过校验，明确建议不要安装；Gadgetbridge 能直接装 `.hwt`，不需要该 APK。[S28]
4. 即使使用，也只解决“上传表盘”，不提供固件或原生代码能力。

### 2.4 OTA 与固件分析（路线 E）

Gadgetbridge 源码中已有通用 Huawei OTA 服务（service `0x09`）、`filelist.xml` 解析与文件传输；对 GT 2 是否完整可用取决于固件和包格式，公开记录主要集中在 GT 4/GT 6 Pro/Fit 4/Band 9 的测试。[S10][S36]

华为官方提供 Health App 与手表端的升级入口，且明确说明升级通知不可关闭、升级后不支持版本回退。[S46] 版本分批推送，检测不到更新时官方建议等待或更新 Health；官方回复还提到正式版版本号通常以偶数结尾、非正式版以奇数结尾，可用作粗略识别但不是安全依据。[S49]

静态分析可行，但需要先拿到可信包。唯一公开的 LTN-B19 全量包候选见第 3 节。[S32][S33][S35]

### 2.5 刷机、救砖与 root（路线 F/G/H）

- **没有公开的 LTN-B19 线刷工具、进入刷写模式的方法、分区表或全量 dump。** XDA 上关于 GT 2 刷 GT 2 Pro 固件的讨论给出否定性观察：GT 2 只有 2 个充电触点（非 4 个数据引脚），无法 USB 连 PC，蓝牙锁定 Health；即使有人读出固件，也没有公开上传工具，只能拆机接触主板才可能进一步操作。[S42]
- **恢复手段有限。** 官方文档给出的常规处理是长按上键强制重启（通用支持页写 12 秒以上，社区恢复经验为 15–20 秒）、通过 Health 重试、恢复出厂或送售后；没有公开的 fastboot/recovery 刷写入口。[S43][S47][S79]
- **第三方“线刷/救砖包”页面缺少方法与验证。** `cfroot.cn` 的 GT 2e/GT 2 Pro 页面写明包内含普通 APK 升级包与 `.bin` 线刷包，`.bin` 需要进入“特殊模式”刷入，GT 2 Pro 页面还明确“不含刷机工具”；页面要求注册/登录，无公开哈希与成功记录。GT 2 46mm（LTN-B19）页面在站内列表中存在，但无法核实内容。[S66][S67][S83]
- **root/越狱无公开路径。** Gadgetbridge 维护者在 2026 年仍表示华为固件由私钥签名、没有公开修改固件方案；GT 2 也没有像初代 Android Wear 华为 Watch 那样的 fastboot/TWRP 生态。[S10][S81]
- **调试口未定位。** 公开拆解给出了主板结构、芯片与防水胶/屏蔽设计，但没有测试点、SWD/UART 丝印或引脚定义；GT 1 的 OpenGT 研究同样结论。[S36][S69][S70] STM32L4R9 系列支持 SWD 与 RDP/WRP/PCROP，但 LTN-B19 是否开放、保护等级为何，均未知。[S36]

### 2.6 官方 Lite Wearable HAP（路线 I）

这是华为允许的“在手表上运行自写 JS 逻辑”的方案，与 root/越狱不同。

- 设备归属：官方 FAQ 把 GT 系列归为 Lite Wearable，列出 WATCH GT 2（API 5）、GT 2 Pro（API 6）、GT 3（API 6）、GT 4（API 10）、GT 5（API 12）；GT 真机不能像 Wearable 那样直接连 DevEco Studio，需要手动签名、在调试 Profile 注册设备，再把 HAP 拷到手机 `/sdcard/haps/`，由运动健康配对后通过“应用调测助手”安装。[S53]
- 手机依赖：Lite Wearable 调试依赖 HarmonyOS NEXT 之前的华为手机上的运动健康 + 应用调测助手，暂不支持新版 HarmonyOS NEXT 手机直接调试。[S52][S53]
- 固件依赖：中国大陆版 GT 2 46mm 的 `11.2.15.10` 更新说明明确写“支持安装丰富的第三方应用”，入口为运动健康 > 设备 > HUAWEI WATCH GT 2 > 应用市场；同时注明高德地图、第三方应用安装仅限中国大陆地区，iOS 手机不支持高德地图。GT 2 46mm 需先升到 `1.2.13.62` 才收到推送。[S54][S55] 海外版 GT 2e 用户询问时，华为客服回复海外版不支持 AppGallery。[S59]
- 语言与 API：GT 2 Pro 开发者问答中，官方回复该表属 Lite Wearable，只支持 JS，不支持 Java；GT 2 的 API 5 能力更少。[S75] 第三方开发者指出 Lite Wearable 缺少部分蓝牙 API，导致 Nuki 无法支持 GT 2 Pro。[S77]
- 应用分发背景：2021 年 Fitify 是 GT 2 Pro 首个海外第三方 Lite OS 应用；2022 年中国区 GT 2/GT 2e 才通过固件开放应用市场安装第三方应用。[S55][S76]
- 早期真机部署流程依赖通过“应用调测助手”获取手表 UDID、在开发者网站/AGC 注册设备并手工配置证书，2021 年的教程甚至要求邮件申请 `.p7b/.cer`；2026 年官方文档改为 AGC 调试 Profile 流程。[S78][S52][S53]

## 3. 固件与资源

### 3.1 版本命名与已知版本

观察到的版本格式为四段数字 `<major>.<minor>.<patch>.<build>`，前面加型号，例如 `LTN-B19 1.0.13.20`、`LTN-B19 11.0.17.6`。固件包内部另有代号和组件版本：

- 代号 `Latona` 对应 GT 2；`Fortuna` 对应 GT 1。[S35]
- 组件清单 `com.huawei.LTN-B19.firmware`；包内文件按 MCU、BT、DSP、APP 分组件列出子版本，包名 `Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk` 是整体版本标签。[S35]
- 版本存在两条并行号段：`1.0.x` 与 `11.0.x/11.2.x`。4PDA 记录 `11.0.14.90` 曾从 `1.0.13.26` 推送，说明存在 `1.x → 11.x` 升级链；不同地区/渠道会走不同号段，不能简单按数字大小比较新旧。[S38][S58][S59][S61]
- 中国区 46mm 还有 `11.2.x` 分支（如 `11.2.15.10`），全球版同期为 `11.0.15.10` 或 `1.0.15.10`；`11.2.x` 承担了第三方应用等中国区特性。[S54][S57]

| 版本 | 型号/地区 | 时间 | OTA 大小 | 公开说明与出处 |
|---|---|---|---|---|
| `1.0.7.16` | LTN-B19 46mm 全球 | 2020-05 | 约 40 MB | 新增训练类型、远程快门等 [S82] |
| `1.0.11.38` | LTN-B19 | 2021-03 | 未知 | Gadgetbridge 已知问题固件（加密/认证差异） [S6][S8][S49] |
| `1.0.12.12` | LTN-B19 | 2021-04 | 24.22 MB | iOS 下载表盘、天气/月相/气压预警/椭圆机步频等 [S58] |
| `1.0.12.16 / 1.0.12.18 / 1.0.12.20` | LTN-B19 | 2021-04 | 未逐条记录 | 更新日志相同，出现“固件通胀”连续替换 [S58] |
| `1.0.13.20` | LTN-B19 46mm 全球 | 2021-08 | 44.21 MB | 系统稳定性优化；对应 cnoim 的完整包 [S60][S32] |
| `1.0.13.26` | LTN-B19 | 2021-09 | 约 53.75 KB（增量） | 全球后续小更新；4PDA 记录其可收到 `11.0.14.90` [S38][S84] |
| `1.0.15.10` | LTN-B19 / DAN-B19（全球） | 2022-03 | 77.02 MB | 睡眠监测与系统稳定性优化 [S59] |
| `11.0.14.90 / 11.0.14.68` | LTN-B19 46mm / DAN-B19 42mm（全球、中国） | 2021-12 | 227 MB / 206 MB | PIN 锁、运动时 AOD、Petal Maps 等 [S61] |
| `11.2.15.10` | LTN-B19 46mm 中国区 | 2022-03 | 大包（约 1 小时升级） | 中国区应用市场、第三方应用安装；前置 `1.2.13.62` [S54] |
| `11.0.17.6 / 11.2.17.6` | LTN-B19（全球 / 中国、日本） | 2023-01 | 未记录 | 系统稳定性；官方日本页记录 46mm 于 2023-01-05 到 `11.2.17.6`，42mm 停在 `11.0.15.10` [S56][S57] |

截至 2026-12-15，我没有找到 2023-01 之后 GT 2 官方固件更新的可核实公开记录。Huawei 日本支持页把 GT 2 46mm 最新版本列为 `11.2.17.6`（2023-01-05），GT 2 Pro 为 `11.2.11.6 / 11.0.11.6`。[S56]

### 3.2 固件来源与可信度

| 来源 | 提供内容 | 获取条件 | 可信度/校验状态 | 建议用途 |
|---|---|---|---|---|
| 华为 Health 官方 OTA | 与账号、型号、地区、当前版本匹配的增量/全量包（界面上通常只显示“传输+安装”，未必暴露原始文件） | 自有手表、手机、账号；需遵守官方服务条款；不同地区分批推送 [S46][S49] | 来源可信，但本次未抓取、未验证手机端缓存/抓包路径 | 最可信的版本与行为基线；优先以官方更新记录核对其他来源 |
| GitHub `cnoim/ltn_b19_1_0_13_20` release `full` | `filelist.xml`（809 B）、`changelog.xml`（55,642 B）、`Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk`（180,205,441 B） | 直接下载，无需登录 [S32][S33] | **低–中**：仓库仅 1 提交、无许可证、README 只有 “HUAWEI GT 3 PACKAGE”、About 把型号写成 `LTN-B29`；无公开发布 SHA256；MD5 仅见二手研究转述 [S32][S35] | 仅用于离线格式研究与哈希清单；禁止直接刷入 |
| 4PDA `showtopic=1039071` | 固件版本/测试版跟踪、讨论与部分附件；索引可见 `11.0.14.x` beta 时间线 [S38] | 论坛账号、附件权限；本次直接访问触发反机器人验证 | 社区信息；附件未验证 | 版本时间线与用户现象交叉参考 |
| `cfroot.cn` / `cfrom.cn` | LTN-B19 1.0.3.62、GT 2e、GT 2 Pro 等“官方固件升级包线刷包救砖包”；同类页面标注含 APK 与 `.bin`，登录后可见下载 | 注册/登录、积分或付费；GT 2 Pro 页明确“不含刷机工具” [S66][S67][S83] | **低**：无哈希、无独立成功记录，“特殊模式”无公开定义 | 只记录为高风险线索；不下载、不刷 |
| HalabTech | `Latona-B19` 等华为服务固件，如 1.0.2.38（409 MB）、B19S 1.0.5.56（283 MB）等 | 商业下载，页面标价 [S68] | **未知**：服务包命名与大小与 OTA 不同，来源/哈希未验证 | 仅说明“存在商业服务包市场”，不采用 |
| 博客/新闻（HuaweiBlog、Schmidtisblog、HuaweiCentral、Notebookcheck） | 版本号、OTA 大小、changelog、地区差异 | 公开 | 中：多为读者截图/官方 changelog 转述，适合版本时间线，不能当固件文件源 | 交叉核对版本与地区 |
| Telegram/网盘转存的“固件”“表盘” | 表盘与工具居多，固件来源难追溯 | 公开频道/私聊 | 未知，难以追溯原始来源与哈希 | 仅用于表盘样本或线索；不建议使用其中固件 |

**官方 OTA 文件是否能从手机端留存**：Gadgetbridge 贡献者提到华为主要分发 OTA 补丁，且没有稳定公开的获取工具；本次没有验证 Health App 在 Android 上的缓存位置或可提取性。[S10] 如果机主在自有账号下做被动观察，应先确认服务条款与当地法律，只记录哈希与清单，不把固件本体提交到公开仓库。

### 3.3 文件格式、校验与签名

#### `.hwt`（表盘包，不是固件）

- ZIP，包含 `description.xml`、`com.huawei.watchface`、`preview/`；`com.huawei.watchface` 为二进制布局 + 图片体，旧版 GT 2e 模板结构为 16B 头 + proto + FAT + 8B marker + BGRA/RLE 图片体。[S22][S23]
- 布局由 protobuf 风格字段表示图片、数字、组件位置和绑定；没有公开完整 schema，社区靠样本差分得到。Fit 3 的 v2 格式文档列出静态图片、数字、图片列表、AOD、自定义槽位等字段，但 GT 2 使用旧模板，不应直接套用 v2 全部结论。[S23][S28]
- `description.xml` 中 `screen` 为屏幕规格代码（如 `HWHD02` 对应 454×454，`HWHD01` 对应 390×390，社区文档）；`version` 是表盘版本，不是固件版本。[S23][S50]

#### 固件包（GT 2 1.0.13.20 证据）

按 OpenGT 对 `cnoim/ltn_b19_1_0_13_20` release 的转述：

- 外层是 ZIP，根目录 `filelist.xml` 描述组件 `com.huawei.LTN-B19.firmware`，每个 `<file>` 记录 `spath/dpath/operation/md5/size/packageName/versionName/versionCode`，另有 `changelog.xml` 与 `.bin.apk`。[S35]
- `filelist.xml` 中记录的两个 MD5 为：`changelog.xml` = `D0C22B1578385461F563F0770995F21B`，`Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk` = `34391AFDC64FB19DD1043C7B2C34A3B1`。这两个值来自二手研究 [S35]，本次未下载文件复核。[S32][S33]
- 公开 release API 没有提供 `sha256` 字段；**目前没有该包的公开 SHA256**。拿到文件后应由机主在隔离目录计算并记录 SHA256，同时核对 `filelist.xml` 的 MD5 与字节数。
- `.bin.apk` **不是 APK，也不是 ZIP**。OpenGT 对前 256 KB 头的分析显示：`0100 8800 5606 0000 0100 0000` 开头，含 16 字节代号 `Latona\0`、16 字节版本 `1.0.13.20\0`、构建日期 `2021.08.14\0` / 时间 `13:08:07\0`、组件表（条目含 u16 id、偏移/大小、名称、16B+16B 哈希、组件版本串）与压缩载荷。[S35] 该分析只覆盖包前部与头结构，不代表完整格式或签名位置已确认。
- 新版本格式（GT 3 等）的 `filelist.xml` 增加 `sha256` 与 `osVersion` 字段；GT 2 这代清单只有 MD5，说明格式随代际演进。[S35]
- **签名与加密**：Gadgetbridge 贡献者明确称固件由华为私钥签名；社区开发者提醒新版固件的手表应用安装与表盘安装带有服务端签名/校验。对 `1.0.13.20` 的签名块位置、算法、是否防回滚，目前没有公开分析。[S10][S11][S28] 因此应把 `.bin.apk` 当作“未解析的签名固件容器”，不要因为前 256 KB 未见独立签名块就判断无签名。
- 清单中的 MD5 只用于传输完整性；攻击者可同时改文件与清单，不能作为信任根。也不要依赖 `cnoim` 仓库的 release 页面或 commit 历史作为来源证明。[S32][S35]

#### 建议的离线校验命令（机主在隔离目录执行）

```bash
# 只对已经合法获取的文件运行；不要构建/执行其中任何程序
sha256sum Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk
md5sum Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk
unzip -l ltn_b19_1_0_13_20.zip
unzip -p ltn_b19_1_0_13_20.zip filelist.xml
xxd -l 128 Latona_mcu_bt_dsp_app_1.0.13.20.bin.apk
```

记录四项：文件字节数、SHA256、清单内 MD5、清单内声明的型号/版本/组件名。若与 release 元数据或 research 记录不一致，停止后续分析并保留原文件。

### 3.4 表盘与文档资源（非固件）

- 4PDA GT 2 固件主题：版本/测试版时间线；官方固件主题与“表盘目录”分开维护。[S38][S40]
- 4PDA 表盘目录：大量 GT 2 46mm `.hwt` 附件（含俄语日期/星期、点击区、伪 AOD），可作为格式样本来源；下载需要论坛账号。[S40]
- XDA GT 2 自定义表盘帖与 Watch GT/GT2 合集：早期安装教程、工具与表盘分享。[S41][S45]
- 华为开发者官方表盘设计指导（GT 2 454×454、`.hwt` 导出、设计师账号测试）；Theme Studio 下载页仍在线。[S50][S51]
- 华为官方 Lite Wearable 文档：项目模板、签名、调测助手安装、常见错误码。[S52][S53]
- 社区 HWT 格式与工具文档：`hwt-gt2e/docs/WATCHFACE_RESEARCH.md`、`lclpsoz/huawei-hwt-from-scratch`、OpenGT `research/`。[S23][S28][S35]

## 4. 工具与脚本仓库

元数据查询时间：2026-12-15（GitHub API / Codeberg API）。Star 会变化；“未声明”表示仓库没有许可证文件，默认不等于可自由使用。可用性评价基于 README、代码与公开 issue，**本次没有克隆或运行任何仓库**。

| 仓库 | 用途 | 语言 | 最近更新 | Star | 许可证 | 可用性/可信度 |
|---|---|---|---|---|---|---|
| [`Freeyourgadget/Gadgetbridge`](https://codeberg.org/Freeyourgadget/Gadgetbridge)（GitHub 镜像已归档） | 开源替代客户端；GT 2 配对、通知、健康同步、天气、表盘/固件安装 | Java | 2026-12-14；release 2026.11.1（2026-11-07） | Codeberg 2,090；GitHub 镜像 4,625（归档） | AGPL-3.0 | **高**：GT 2 已长期支持；注意 BR 重连、老固件关闭 Encryption、运动同步未解 issue。使用 Codeberg，不用 GitHub 归档镜像 [S6][S7][S8][S15][S16] |
| [`zyv/huawei-lpv2`](https://github.com/zyv/huawei-lpv2) | 纯 Python LPv2 帧/TLV/服务实现与 wiki | Python | 2022-04-19 | 49 | MIT | **中高**：协议参考价值高，已停更；以 BLE 手环为主，非 GT 2 RFCOMM 客户端 [S17] |
| [`psolyca/huawei-lpv2`](https://github.com/psolyca/huawei-lpv2) | `zyv` 分支，补充设备/协议研究 | Python | 2023-01-22 | 3 | MIT | **中**：活跃度低；与 Gadgetbridge 华为开发者研究相关 [S18][S19] |
| [`Silenttttttt/hwt-gt2e`](https://github.com/Silenttttttt/hwt-gt2e) | 从图片构建 `.hwt`、查看/解包、FAT 修补、ADB+GB 推送 | Python | 2026-05-19 | 2 | 未声明 | **中**：GT 2e 实测；代码与格式文档清楚，GT 2 未验证；作者警告 Termoe 模板冻结 [S22][S23] |
| [`zhy8388608/Huawei_Watchface_Unpacker`](https://github.com/zhy8388608/Huawei_Watchface_Unpacker) | 解包 `.hwt`/`com.huawei.watchface` 图片（Coolapk `wzsx150`） | Python | 2023-10-05 | 2 | 未声明 | **中低**：解包用途明确；无重打包说明；未在 LTN-B19 验证 [S24] |
| [`jgreffe/HuaweiWatchfaceExtractor`](https://github.com/jgreffe/HuaweiWatchfaceExtractor) | Java 提取 `.hwt`/`com.huawei.watchface` 图片 | Java | 2020-10-13 | 27 | GPL-3.0 | **中低**：老牌、使用简单，仅提取；不生成表盘 [S25] |
| [`BlackHatDevX/Huawei-Watchface-Extractor-Python`](https://github.com/BlackHatDevX/Huawei-Watchface-Extractor-Python) | Python 提取 HWT 图片 | Python | 2023-09-17 | 16 | MIT | **低**：提取功能单一，本次未验证 [S26] |
| [`NanoGolum/HuaweiWatchfaceRepacker`](https://github.com/NanoGolum/HuaweiWatchfaceRepacker) | Windows 控制台 unpack/repack `.hwt`，替换同尺寸 PNG | Pascal（Delphi） | 2025-02-10 | 4 | 未声明 | **中低**：作者只在 GT 3 检查；仅换图，不改布局；Windows 工具 [S27] |
| [`lclpsoz/huawei-hwt-from-scratch`](https://github.com/lclpsoz/huawei-hwt-from-scratch) | 从零读写 HWT v2、布局模拟器、数据绑定文档 | Python | 2026-11-30 | 0 | MIT | **中（研究）**：文档最细，仅 Fit 3 `HWHD13` 实测，不能直接用于 GT 2 旧格式 [S28] |
| [`emrahb-ai/Huawei-hwt-Watchface-Extractor-Repack-Tools`](https://github.com/emrahb-ai/Huawei-hwt-Watchface-Extractor-Repack-Tools) | Python HWT 提取/编辑/重打包 | Python | 2026-12-03 | 0 | 未声明 | **低**：新仓库、无许可证、无独立使用记录 [S29] |
| [`404foundOwO/huawei-watchface-editor`](https://github.com/404foundOwO/huawei-watchface-editor) | 浏览器内 HWT 表盘编辑器 | JavaScript | 2026-12-02 | 0 | MIT | **低**：非常新，未验证，不能作为主工具 [S30] |
| [`cnoim/ltn_b19_1_0_13_20`](https://github.com/cnoim/ltn_b19_1_0_13_20) | 存放 LTN-B19 1.0.13.20 全量包 release 资产 | 无代码 | 2024-12-31 | 0 | 未声明 | **低（来源）**：公开包候选；仓库与 README 有明显笔误，无 SHA256；仅离线研究 [S32][S33] |
| [`Sagiroth/opengt`](https://github.com/Sagiroth/opengt) | GT 1（FTN-B19）研究、LPv2 codec、表盘构建与天气字段注入 | Python | 2026-08-10 | 2 | 未声明 | **中高（参考）**：真机验证的平台是 GT 1，不是 LTN-B19；方法可迁移需重测 [S34][S35][S36] |
| [`01luyicheng/huawei-gt2`](https://github.com/01luyicheng/huawei-gt2) | GT 2 Linux Python 客户端，RFCOMM + LPv2，离线测试 | Python | 2026-11-30 | 0 | MIT（README/pyproject） | **低–中**：传输结论有旁证，代码自称未真机验证，需要机主提供密钥；适合协议验证起点 [S20][S21] |
| [`xuegao-tzx/2048-HarmonyOS-Lite`](https://github.com/xuegao-tzx/2048-HarmonyOS-Lite) | 可在 GT 2 运行的 Lite Wearable 2048 JS 应用示例 | JavaScript | 2022-02-12 | 12 | MPL-2.0 | **中（样本）**：已归档的老 SDK 工程，用于理解 HAP 结构/签名流程，不适合直接现代构建 [S31] |
| [`kusurin/huawei-watch-face`](https://github.com/kusurin/huawei-watch-face) | 390×390 GT 2 / MagicWatch 2 表盘资源 | 无代码 | 2025-08-23 | 1 | 未声明 | **低**：数据样本，仅对 42mm 390×390 有意义 [S5] |

**选型建议**

- 先复现 `Gadgetbridge`；它是有持续维护、真实用户和公开 issue 的唯一成熟客户端。[S6][S15]
- 表盘格式研究先读 `hwt-gt2e` 的 `WATCHFACE_RESEARCH.md` 与 `zyv/huawei-lpv2` wiki；实现工具可用 `hwt-gt2e` 或自写脚本，但要先验证 LTN-B19 实际表盘头与 `screen` 码。[S22][S23][S17]
- 新仓库（0 star、2026 年末创建）只作为代码线索，不作为可信依赖；它们都没有 LTN-B19 真机证据。

## 5. 失败与风险记录

### 5.1 表盘导致的软砖/冻结

- **Termoe 模板导致系统冻结**：`hwt-gt2e` 对 GT 2e 的测试记录写明，使用 Termoe 构建的表盘安装后手表 OS 冻结，根因未确认（可能是当时的二进制损坏），作者按用户要求标注 “do not use”。同一模板的 `img[50]` 透明度与正常背景一致，因此不能把冻结简单归因于 AOD 缓冲区。[S23]
- **GT/GT2 表盘黑屏与按键无响应**：XDA 帖主报告安装带“点号”文件名的表盘后屏幕关闭、按键无反应，前后变砖两次；其恢复方式是长按上键 15–20 秒，多次重启直到出现预装表盘，再进设置恢复出厂。跟帖者确认需 4–5 次重启。帖子作者把原因归为文件名点号、预览目录缺失或控件过多，但这些属于相关性观察，**不是已确认根因**；同一帖中 Facemaker 作者称超过 20 个控件危险、超过 25 个控件“大概率变砖”。[S43]
- **控件/尺寸限制的经验值**：旧教程建议表盘最多 20 个控件、屏幕全黑则需重置；GT 2e 工具把编码体积压到约 690 KB 以下。[S22][S62]
- **错误模型/屏幕规格的表盘**：社区安装指南提示不同屏幕形状或型号的 HWT 可能被拒绝或显示异常；不要把 390×390（DAN-B19）表盘装到 454×454 LTN-B19。[S5][S64]
- **最新固件签名限制**：Gadgetbridge issue #6199 记录 HarmonyOS 6.1（GT 6）上 `.hwt` 安装进度走完但表盘不出现；维护者把问题归为 HarmonyOS 6.1 及以上服务端校验。GT 2 不在 HarmonyOS 6 分支，但说明“旧固件可装”并非永久保证。[S11][S28]

### 5.2 官方 OTA 中断、卡死与版本回退

- 华为社区 GT 2e 帖主更新时卡在蓝色时钟和进度条，蓝牙断开；跟帖的 GT 2/GT 2 Pro 用户也报告卡住、反复 0–26%。官方客服建议先强制停止 Health 重试、0% 时按住上键重启、再不行送售后。[S47][S48]
- 华为官方支持页列出的升级失败处理包括：保持 Health 前台和屏幕常亮、电量足够、重启、恢复出厂、换手机重试、送售后；**不支持版本回退**。[S46][S47]
- 华为博客 `1.0.2.38` 更新文章的读者评论中（评论时间为 2020-01），用户称 GT 2 42mm 三天后夜间 69% 电量自动关机且无法再开机，客服建议返修；这属于正常固件下的硬件/软件故障样本，不能归因于破解，但说明变砖并非只在刷机时发生。[S86]
- 分区/地区不同导致收不到推送：如中国区 `11.2.15.10` 要求先升到 `1.2.13.62`，`11.0.17.6` 从 `11.0.16.10` 推送；不在前置版本时根本看不到更新。[S54][S57]

### 5.3 固件与刷机风险

- **没有公开成功记录**：未检索到任何 LTN-B19 使用第三方“线刷包”或个人工具刷写成功、救砖成功的可复现报告。商业站点的“官方线刷包/救砖包”无法验证。[S66][S67][S68]
- **商业包缺工具与进入方式**：GT 2 Pro 页面自述“不含刷机工具”，GT 2e 页面说 `.bin` 需“特殊模式”；对普通用户等于无操作说明。[S66][S67]
- **错误型号/分支包**：GT 2 与 GT 2 Pro 硬件有差异（GT 2 Pro 增加无线充电线圈、陶瓷背壳等），XDA 的“GT 2 刷 GT 2 Pro 固件”讨论没有成功案例，并指出充电触点不提供 USB 数据、没有公开上传工具。不要把“SoC 相似”等同于可交叉刷机。[S42][S3]
- **低电量/断电风险**：手表电池仅 455 mAh，官方更新要求 20% 以上电量；OTA 传输可能需要数十分钟到一小时。中断的后果可能是卡启动或需售后。[S47][S61]
- **仓库来源风险**：`cnoim` 的 About 写 `LTN-B29`、README 写 “HUAWEI GT 3 PACKAGE”，但 release 资产名与 OpenGT 记录指向 LTN-B19 `1.0.13.20`。即使其内容可能是真包，也不代表可以信任其来源；先核哈希与型号再用于研究。[S32][S33][S35]

### 5.4 固件批次、地区与认证差异

- **屏幕/内存差异**：LTN-B19（46mm，454×454，32 MB）与 DAN-B19（42mm，390×390，16 MB）是两套硬件与固件分支。[S1][S5]
- **号段与地区分叉**：全球 `1.0.x`/`11.0.x` 与中国区 `11.2.x` 并行；中国区 `11.2.15.10` 的应用市场功能仅限中国大陆，华为客服也确认海外版 GT 2e 不支持 AppGallery。看到“GT 2 支持装应用”的帖子要先问型号、地区、固件分支。[S54][S58][S59]
- **同版本号不同地区行为**：`11.0.14.90` 在中国区曾出现运动数据 bug（运动界面不变、心率 160+ 异常、里程不涨），说明同一版本在不同批次/地区也可能有差异；社区文章要求升级前核对地区版本。[S38]
- **认证/加密差异**：`1.0.11.38` 与较新固件在 Gadgetbridge 上表现不同；HiChain Lite 修复在 2024 年才合入。切换 Health/Gadgetbridge 时 auth key 不匹配是常见“连接失败”原因，不一定需要新配对算法。[S8][S9][S12]
- **应用与表盘签名变化**：旧固件可通过本地 Gadgetbridge 安装第三方 `.hwt`；HarmonyOS 6.1 起出现服务端签名/校验，说明华为在代际之间收紧安装链路。GT 2 具体哪个版本开始有变化，公开材料没有完整时间线。[S10][S11][S28]

### 5.5 安全与供应链风险

- **改版 Health APK**：LSPatch + 未知 Xposed 模块 + 保留原签名，运行在账号/健康数据上下文；社区明确建议不要安装。[S28]
- **旧版非官方 APK/太极模块**：无签名校验、来源多为网盘/论坛；可能带恶意代码，且太极/Xposed 本身可能导致手机 bootloop、数据丢失。[S64][S65][S72]
- **“一键 root”网站**：检索中出现的 `oneclickroot` 类页面只罗列通用参数、无任何型号特定技术步骤或成功证据，属于 SEO/付费服务页面；不能作为 GT 2 可 root 的依据。[S88]
- **个人隐私数据**：配对日志可能包含蓝牙 MAC、设备名后缀、账号 ID、auth key、token；`adb logcat` 的 `huid=`、华为云 `userId`、导出备份中的 authKey 都不应提交。Gadgetbridge 文档本身也展示了从 Huawei Cloud 取 17 位账号 ID 的步骤。[S12]
- **拆机**：iFixit 与维修教程都显示后盖用螺丝 + 胶固定、电池通过柔性排线连到主板、防水依赖胶圈和点胶；拆机会破坏防水并可能拉断排线/损坏屏幕。[S69][S70]

### 5.6 容易走错的方向

- **Android Wear 的华为 Watch（sturgeon）**：fastboot、TWRP、root 均针对机内 Android Wear；GT 2 是 LiteOS + STM32 + Hi1132，没有这些模式。[S71][S81]
- **HiSilicon DVR/NVR 漏洞**：2020 年披露的 HiSilicon 视频监控设备 telnet/9530 问题针对 Xiongmai 等厂商的 DVR/NVR 固件，华为安全公告说明漏洞并非由芯片/SDK 引入；与 Hi1132 手表的蓝牙/RTOS 固件无证据关联，禁止把相关 PoC 当作手表 exploit 使用。[S87]
- **GT 1 研究直接当 GT 2 结论**：GT 1 公开抓包是 BLE GATT FE86/FE01/FE02，GT 2 走 RFCOMM；GT 1 的表盘限制、AOD 绑定、认证版本，以及 GT 2e 的约 690 KB 限制，都不能未经测试直接套用。[S7][S23][S36][S37]
- **“硬件一样就能互刷”**：GT 2 与 GT 2 Pro 同为 STM32L4R9 + Hi1132，但外设、固件分支、签名与型号校验未公开；没有交叉刷机成功案例。[S2][S3][S42]

## 6. 跨型号可迁移方法

| 来源设备 | 已验证或公开方法 | 迁移到 LTN-B19 的假设/限制 | 出处 |
|---|---|---|---|
| Watch GT 1 FTN-B19（STM32L4R9，BLE） | OpenGT 用 Gadgetbridge 天气同步 + 表盘天气字段绑定，在真机显示自定义数据；自写 HWT builder 从种子构建；LPv2 codec 离线解析；BLE GATT 只读观察 | **H1（中）**：HWT 格式与天气字段绑定思路可能迁移，但 GT 1 BLE 认证/传输与 GT 2 RFCOMM 不同，必须重测字段与刷新行为；GT 1 未确认 Hi1132，不能套用其调试口结论 | [S34][S35][S36][S37] |
| GT 2e HCT-B19（454×454） | `hwt-gt2e` 从图片构建 HWT、FAT 修补、ADB+GB 安装；Termoe 冻结教训；约 690 KB 编码限制 | **H2（高）**：同为 454×454 的旧 HWT 模板生态，工具最可能适用于 LTN-B19；但“作者只测 GT2e”，且模板 marker、图片表、AOD 行为可能不同，必须先小范围验证 | [S22][S23] |
| GT 2 Pro VID-B19（454×454，API 6） | Lite Wearable HAP（JS、DevEco、调测助手、UDID/签名）；海外首个 Fitify 应用；与 GT 2 共用 STM32L4R9+Hi1132 | **H3（中低）**：HAP 开发/签名流程可借鉴，但 GT 2 是 API 5，源码需兼容；应用市场/HAP 安装能力在 LTN-B19 上仅见中国区固件说明，海外版是否开放未证实 | [S2][S53][S54][S75][S76][S78] |
| Honor MagicWatch 2 MNS-B19（Kirin A1） | 硬件与 GT 2 同代；共享 HWT 表盘；旧路线同样靠改版 Health/太极或 Xposed 解锁表盘；Gadgetbridge 0.79 起支持 | **H4（中）**：HWT 与客户端方法大概率互通；固件、认证与表盘数量限制不能直接照搬 | [S73][S74][S72][S39][S85] |
| GT 3 / GT 4 / Fit / Band 6+ | 通用 HWT 工具、Fit 3 v2 格式；Gadgetbridge 支持名单更广 | **H5（低）**：HWT v2 字段/屏幕码不同；2026 年新设备出现远程签名；不能把新工具直接用于 GT 2 旧格式 | [S28][S6] |
| Kirin A1 / Hi1132 设备（GT 2 系列、MagicWatch 2、FreeBuds 等） | 公开资料只有产品级拆解、蓝牙/音频功能与 SoC 介绍；没有找到 Hi1132 固件 dump、安全启动、调试口或漏洞利用的公开研究 | **H6（未知）**：低层漏洞知识目前没有可迁移来源；可迁移的只有 HWT/协议/客户端层。不要把手机 Kirin 的 TEE/bootloader 漏洞或视频监控 DVR 漏洞套到 Hi1132 耳机/手表 | [S1][S2][S3][S4] |
| Huawei Watch 1（Android Wear）/ Watch 2 | fastboot、TWRP、root、刷 recovery/系统镜像 | **不可迁移**：不同 SoC、OS、分区与引导链 | [S80][S81] |

### 6.1 迁移假设的验证顺序

1. **先做 HWT 表盘**：用 GT 2e/GT 2 Pro 已知可用 `.hwt` 作只读样本，比较 GT 2 官方表盘头与模板的差异；再替换一张背景，在机主手表上验证。不要首次就使用带复杂点击区/伪 AOD/大图层的模板。[S22][S23]
2. **再做数据通道**：在 Gadgetbridge 中确认天气同步到 GT 2，再尝试把温度字段绑定到自制表盘显示；如果天气值无法在表盘上刷新，动态表盘路线停止。[S34][S28]
3. **最后做 HAP**：只读检查当前 LTN-B19 固件是否有“应用市场/应用调测助手可识别”的入口；如果必须改刷中国区固件才能获得，先评估回退风险，不把改刷作为验证 HAP 的前置条件。[S53][S54]
4. **低层研究放到有牺牲机之后**：先证明 SWD/调试口存在且只读可访问，再讨论 dump 与写入；没有备份与恢复路径前不做任何写入。[S36][S42]

## 7. 我们项目最应优先验证/复现的 5 条路线

排序原则：先做不拆机、可回退、能产生公开证据的路线；把高风险或依赖硬件的路线放到最后。暂不把“改版 Health 侧载表盘”“第三方线刷包”“OTA 重放/改固件”列为优先路线，因为它们要么过时且供应链风险高，要么缺少恢复路径。

### 路线 1：Gadgetbridge + 自建 `.hwt` 基线（最高优先）

- **理由**：这是唯一有持续维护、真实 GT 2 用户和完整公开 issue 的路线。[S6][S15] 能同时验证客户端配对/加密、表盘安装、通知/天气与健康同步，是后续所有表盘/协议实验的基础。
- **复现内容**：用最新 Codeberg/F-Droid 版本配对 LTN-B19；记录完整固件版本与连接日志；用 GT 2e/GT 2 Pro 工具或自写脚本从一张简单表盘生成仅换背景的 `.hwt`，经 Gadgetbridge 安装；对照确认显示、触摸、切换表盘正常。
- **机主操作**：准备 Android 手机、备份运动健康数据、断开或卸载官方 Health（或按不加复位的方式输入账号 ID，但不要把 ID 写入仓库）；满电后安装自建 `.hwt`。不拆机。
- **成功判据**：配对成功、设备状态 “Connected”、通知/电量/时间可用、自建表盘可安装并切换、重启后仍可用；全程无账号 ID/密钥进入仓库。[S6][S12]
- **停止条件/风险**：表盘安装后黑屏或触摸失灵时，立即长按上键 15–20 秒强制重启，并尝试多次重启回到预装表盘，再恢复出厂；不要连续安装来源不明的表盘。[S43][S79] 老固件配对失败时先试开发者设置关闭 Encryption，不要反复重置。[S6][S8]

### 路线 2：`1.0.13.20` 固件包的取证与离线静态解包

- **理由**：固件是判断 OTA 格式、签名边界和“能否改包”的唯一入口；当前只有二手研究与一个低可信 GitHub 镜像。[S32][S35] 先把“包是什么”核实清楚，才能评估任何刷机/救砖说法。
- **复现内容**：获取一份可合法使用的 LTN-B19 `1.0.13.20` 包（优先用自己的账号从官方渠道观察到的包，或把 cnoim release 当候选）；在隔离环境计算 SHA256/MD5/字节数；解析 `filelist.xml`；确认 `.bin.apk` 头、代号、版本、构建日期、组件表；对比 OpenGT 给出的前 256 KB 字段，记录未确认的签名/压缩位置。
- **机主操作**：如果选择官方 OTA 观察，需要机主在自有手机与账号上操作（是否可留存取决于 Health 版本与权限，本文未验证）；如果使用 cnoim 候选，只需机主下载到 `local/` 隔离目录并在分析前核对哈希。**不刷机、不安装包内任何文件。**
- **成功判据**：能复现 `filelist.xml` 组件名/版本、MD5、文件大小；能把包结构与公开 GT 3/旧 GT 2 描述区分开；明确写出“签名是否可见、未知点是什么”。[S35]
- **停止条件/风险**：若包型号/清单不是 `com.huawei.LTN-B19.firmware` 或哈希不符，立即停止分析；包本体不提交公开仓库。不要因 `cnoim` 页面可访问就信任其来源。[S32][S33]

### 路线 3：RFCOMM/LPv2 数据通道与“天气字段驱动动态表盘”

- **理由**：不需要 root 或改固件就能创造新功能，且 GT 1 已证明同类思路可跑通。[S34] 同时可核实 GT 2 的经典蓝牙传输、认证与天气服务，为后续 Linux 客户端提供真实 PCAP/日志。
- **复现内容**：用 Android HCI snoop（或 Gadgetbridge debug 日志）被动确认 GT 2 的 BR/RFCOMM SDP 服务与 LPv2 帧；验证天气推送后手表天气页更新；构造一个只绑定温度/最高温/最低温字段的自制表盘，通过 Gadgetbridge 推送天气，观察表盘是否刷新；若走 `01luyicheng/huawei-gt2`，先在离线 Mock 测试，再由机主提供一次性密钥做只读设备信息查询。
- **机主操作**：在自有手机上开启蓝牙 HCI snoop 日志、复现一次 Gadgetbridge 连接与天气同步，把日志放 `local/` 并脱敏（MAC、设备名、账号 ID、auth key、token 全部删除）；需要时向 Linux 客户端输 16 字节密钥（不写入 shell history、不提交）。不拆机。
- **成功判据**：抓到含 `5A` 帧、SDP UUID、服务/命令号的脱敏日志；天气页或表盘绑定字段随推送变化；Linux 客户端只读命令成功或明确失败点。[S21][S7]
- **停止条件/风险**：不要主动写入未文档化服务（0x3802/0x4A02 或无关 UUID）；天气字段会覆盖真实天气显示，测试后切回；如果表盘绑定不刷新，停止该分支，不反复发畸形包拖死连接。[S37][S34][S14]

### 路线 4：LTN-B19 的 Lite Wearable HAP 可行性与边界

- **理由**：这是唯一能运行自写业务逻辑的官方允许路径；GT 2 被官方列为 API 5，但中国大陆以外/全球固件是否开放 App Market 和调测助手安装，目前没有证据。[S53][S54]
- **复现内容**：先只读检查 LTN-B19 当前固件设置/运动健康中是否存在应用市场或第三方应用入口；记录固件型号/地区。若已有入口或机主愿意用一台旧华为手机测试，用 DevEco Studio 的 `[Lite] Empty Ability` 建最小 Hello World（API 5、JS），按 AGC 手动签名流程注册设备 UDID，把 HAP 放 `/sdcard/haps/`，用运动健康 + 应用调测助手尝试安装。
- **机主操作**：需要一台 HarmonyOS NEXT 之前的华为手机、运动健康、应用调测助手、华为开发者账号；给手表注册调试 Profile 时 UDID 属于设备标识，别提交到仓库。不要为了测试 HAP 先把全球版固件改刷成中国区包。不拆机。
- **成功判据**：在安装前能确认设备入口/调测助手识别；若安装成功，记录 API 5 支持的最小能力（页面、按钮、存储/传感器）与限制；若没有入口，形成“LTN-B19 全球固件不支持，需中国区分支或放弃”的明确结论。[S52][S53][S75]
- **停止条件/风险**：安装失败常见错误有 31 签名、40 配置、47 API 版本、10 内存、15 应用数量上限；先按官方排查，不通过破除签名绕过。[S52] 不要在国际版上尝试未知来源 HAP。

### 路线 5：仅在牺牲机上进行硬件/调试口侦察（最后，门槛最高）

- **理由**：如果未来要回答“能否 dump/改固件/root”，最终必须面对 STM32L4R9 的调试口、RDP 状态与 Flash/NAND 布局；但这些在公开资料中完全空白，而且直接拿主力机拆机实验风险过高。[S36][S69][S70]
- **复现内容**：先取得一台外观/主板可牺牲的同型号机或主板；按维修手册拆后盖，拍高清主板正反面、屏蔽罩、测试点与芯片丝印；确认主控确为 STM32L4R9、蓝牙确为 Hi1132，再查 SWD/UART/BOOT0/NRST 候选焊盘。只在确认引脚后用调试器做**只读设备识别**（读 IDCODE/保护状态），不写 option bytes、不擦除、不做非隔离的带电测量。
- **机主操作**：需要机主另购牺牲机并执行拆机（或用维修视图照片做预判）；需要万用表、绝缘镊子、防静电手环、放大镜/显微镜，必要时热风与撬片；不要用主力机练手。需要拆机。
- **成功判据**：拿到可发表的板级照片与测试点表；能证明调试口是否存在及保护状态（RDP0/1/2 或等效）。若保护关闭不可读，结论就是“公开软件路线为唯一现实路径”，据此关闭低层投入。
- **停止条件/风险**：不可逆操作（解除 RDP1、写 option bytes、擦 Flash、改 fuse）一律禁止；RDP2 或读保护未知视为锁定；没有完整原始备份与可验证恢复链前不加载任何程序。拆机本身会破坏防水、可能撕裂电池/排线并失去保修。[S36][S69][S70]

## 参考来源

- [S1] TechInsights, Deep Dive Teardown of the Huawei Watch GT 2 DAN-B19 Smartwatch（STM32L4R9ZI + Hi1132GFCV110）: https://www.techinsights.com/products/ddt-2001-803
- [S2] TechInsights, Deep Dive Teardown of the Huawei GT 2 Pro VID-B19 Wristwatch（STM32L4R9ZI 应用处理器、ST 无线充电接收器）: https://www.techinsights.com/products/ddt-2108-803
- [S3] EEWorld/EEFocus, Huawei WATCH GT2 Pro disassembly（Hi1132 Kirin A1、STM32L4R9、4GB Toshiba Flash 等）: https://en.eeworld.com.cn/news/qrs/eic530011.html
- [S4] HUAWEI WATCH GT 2 官方产品页（Kirin A1 双芯片设计）: https://consumer.huawei.com/ca/wearables/watch-gt2
- [S5] Notebookcheck, Huawei Watch GT 2 Smartwatch Review（46mm 32MB RAM/4GB ROM、42mm 16MB RAM、390×390 与 454×454）: https://www.notebookcheck.net/Huawei-Watch-GT-2-Smartwatch-Review-Stupendously-smart-but-buggy.439541.0.html
- [S6] Gadgetbridge, Huawei / Honor devices（GT 2 Mostly supported、已知问题）: https://gadgetbridge.org/gadgets/wearables/huawei-honor
- [S7] Gadgetbridge issue #3890, “Huawei Watch GT2 no automatic reconnect option”（维护者确认 GT 2 为蓝牙经典设备）: https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/3890
- [S8] Gadgetbridge issue #4941, “Huawei Watch GT 2 dont add in app”（1.0.11.38、关闭 Encryption、PR #6009）: https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/4941
- [S9] Gadgetbridge issue #3542, “Unable to pair: Huawei Watch GT2”（HiChainLite 算法修复 #3544，GT 2 确认）: https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/3542
- [S10] Gadgetbridge issue #6271, “Huawei Watch Fit 3 – Remaining Questions After Extensive Testing”（维护者关于私钥签名、无公开固件获取工具、服务端表盘签名的回复）: https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/6271
- [S11] Gadgetbridge issue #6199, “Huawei watchos (HarmonyOS 6.1) is unable to install .hwt watchfaces”: https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/6199
- [S12] Gadgetbridge, Huawei/Honor pairing（不恢复出厂配对、账号 ID/auth key）: https://gadgetbridge.org/basics/pairing/huawei-honor-pairing
- [S13] Gadgetbridge 0.78.0 release blog（首次支持 Huawei Watch GT、GT 2）: https://gadgetbridge.org/blog/release-0_78_0/
- [S14] Gadgetbridge PR #6367, “Huawei: recover automatically from authentication failures and handshake stalls (BR transport)” （开放中；BR 认证重连、HiChain、GT2 issue #3890 关联）: https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/6367
- [S15] Gadgetbridge Codeberg repository（API 元数据：2,090 stars，release 2026.11.1）: https://codeberg.org/Freeyourgadget/Gadgetbridge
- [S16] Gadgetbridge issue #4857, “Huawei Watch GT2 Exception synchronizing workout”: https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/4857
- [S17] zyv/huawei-lpv2（纯 Python LPv2，MIT）: https://github.com/zyv/huawei-lpv2
- [S18] psolyca/huawei-lpv2（fork，MIT）: https://github.com/psolyca/huawei-lpv2
- [S19] psolyca, “Honor Band 4 RE” gist（LPv2/LPv3、设备 ID、命令列表）: https://gist.github.com/psolyca/68fdfee0960737c1234f8d7f7a6c143a
- [S20] 01luyicheng/huawei-gt2（GT 2 Linux Python 客户端，RFCOMM、SDP UUID、离线测试）: https://github.com/01luyicheng/huawei-gt2
- [S21] 01luyicheng/huawei-gt2, `docs/PROTOCOL_NOTES.md`（LPv2 帧/TLV/握手/设备配置/健康/天气）: https://github.com/01luyicheng/huawei-gt2/blob/main/docs/PROTOCOL_NOTES.md
- [S22] Silenttttttt/hwt-gt2e（GT 2e HWT 工具与模板，Python）: https://github.com/Silenttttttt/hwt-gt2e
- [S23] hwt-gt2e, `docs/WATCHFACE_RESEARCH.md`（HWT 格式、FAT、Termoe 冻结、690KB 限制、安装流程）: https://github.com/Silenttttttt/hwt-gt2e/blob/main/docs/WATCHFACE_RESEARCH.md
- [S24] zhy8388608/Huawei_Watchface_Unpacker（Coolapk wzsx150，HWT 解包）: https://github.com/zhy8388608/Huawei_Watchface_Unpacker
- [S25] jgreffe/HuaweiWatchfaceExtractor（Java，GPL-3.0）: https://github.com/jgreffe/HuaweiWatchfaceExtractor
- [S26] BlackHatDevX/Huawei-Watchface-Extractor-Python（MIT）: https://github.com/BlackHatDevX/Huawei-Watchface-Extractor-Python
- [S27] NanoGolum/HuaweiWatchfaceRepacker（Delphi/Pascal，Windows）: https://github.com/NanoGolum/HuaweiWatchfaceRepacker
- [S28] lclpsoz/huawei-hwt-from-scratch（HWT v2 格式、Fit 3 实测、改版 Health APK 风险提示）: https://github.com/lclpsoz/huawei-hwt-from-scratch
- [S29] emrahb-ai/Huawei-hwt-Watchface-Extractor-Repack-Tools: https://github.com/emrahb-ai/Huawei-hwt-Watchface-Extractor-Repack-Tools
- [S30] 404foundOwO/huawei-watchface-editor（浏览器编辑器，MIT）: https://github.com/404foundOwO/huawei-watchface-editor
- [S31] xuegao-tzx/2048-HarmonyOS-Lite（GT 2 可运行的 Lite 应用示例，MPL-2.0）: https://github.com/xuegao-tzx/2048-HarmonyOS-Lite
- [S32] cnoim/ltn_b19_1_0_13_20（LTN-B19 1.0.13.20 全量包 GitHub 仓库）: https://github.com/cnoim/ltn_b19_1_0_13_20
- [S33] cnoim/ltn_b19_1_0_13_20 release `full`（资产名与大小）: https://github.com/cnoim/ltn_b19_1_0_13_20/releases/tag/full
- [S34] Sagiroth/opengt（GT 1 FTN-B19 研究、天气字段表盘、LPv2 codec）: https://github.com/Sagiroth/opengt
- [S35] Sagiroth/opengt, `research/ftn-b19-firmware-sources-and-ota-server.md`（GT 2 `1.0.13.20` `.bin.apk` 头分析、`filelist.xml` MD5、Latona/Fortuna 代号）: https://github.com/Sagiroth/opengt/blob/main/research/ftn-b19-firmware-sources-and-ota-server.md
- [S36] Sagiroth/opengt, `research/ftn-b19-custom-firmware-gap-analysis.md`（GT 1 硬件、STM32 保护、无公开自定义固件路径、无测试点）: https://github.com/Sagiroth/opengt/blob/main/research/ftn-b19-custom-firmware-gap-analysis.md
- [S37] Sagiroth/opengt, `research/huawei-uuid-protocol.md`（GT 1 BLE FE86/FE01/FE02、认证与 LPv2 帧）: https://github.com/Sagiroth/opengt/blob/main/research/huawei-uuid-protocol.md
- [S38] 4PDA, “HUAWEI Watch GT 2 - Прошивки”（42 页，版本/beta 跟踪；`11.0.14.90` 时间线）: https://4pda.to/forum/index.php?showtopic=1039071
- [S39] 4PDA, “HUAWEI Watch GT 2 - Обсуждение”（自定义表盘数量、俄罗斯/中国区固件讨论）: https://4pda.to/forum/index.php?showtopic=967235
- [S40] 4PDA, “HUAWEI Watch & HONOR Watch - Каталог циферблатов”（GT 2 46mm `.hwt` 样本、伪 AOD 描述）: https://4pda.to/forum/index.php?showtopic=1001247
- [S41] XDA, “Huawei Watch GT 2 custom faces”（2019，旧版 Health beta/中国区 ID 安装方法）: https://xdaforums.com/t/huawei-watch-gt-2-custom-faces.3989271
- [S42] XDA, “GT2 with GT2 pro firmware”（跨型号刷机否定讨论、2 触点/无 USB）: https://xdaforums.com/t/gt2-with-gt2-pro-firmware.4189453
- [S43] XDA, “Watch GT bricked by theme”（表盘黑屏/按键无响应、长按 15–20 秒恢复、控件数量风险）: https://xdaforums.com/t/watch-gt-bricked-by-theme.4033729
- [S44] XDA, “Huawei Watch GT firmware dump , mods and flashing”（无公开 dump/mod/flashing 方案；用户报告不兼容表盘锁死）: https://xdaforums.com/t/huawei-watch-gt-firmware-dump-mods-and-flashing.4350685
- [S45] XDA, “how to translate custom watchface”（提取 `com.huawei.watchface` 图片、需要原 `.hfm` 工程）: https://xdaforums.com/t/how-to-translate-custom-watchface.4035683
- [S46] 华为支持, “Updating your HUAWEI watch/band”（升级通知不可关闭、更新后不支持版本回退）: https://consumer.huawei.com/en/support/content/en-us16066728
- [S47] 华为支持, “My HUAWEI wearable device fails to update”（升级失败排查、恢复出厂、送修）: https://consumer.huawei.com/en/support/content/en-us15868264
- [S48] 华为社区, “My huawei watch gt2e stuck on update”（GT2/GT2e/GT2 Pro 用户卡更新、客服重试步骤）: https://consumer.huawei.com/en/community/details/My-huawei-watch-gt2e-stuck-on-update/topicId-148921
- [S49] 华为社区, “Watch GT2 not updating”（分批推送、正式版偶数/非正式版奇数尾号、旧固件 1.0.11.38）: https://consumer.huawei.com/en/community/details/topicId-164038
- [S50] 华为开发者, “The Customized Watch Face of Sport Watch Face Design Guidance”（GT 2 454×454、`.hwt` 导出、开发者账号测试）: https://developer.huawei.com/consumer/en/doc/sportwatch-diy
- [S51] 华为开发者, “Downloading Development Tools”（Theme Studio 支持 GT 系列表盘）: https://developer.huawei.com/consumer/en/doc/content/themes-design-tools-0000001054531194
- [S52] 华为 HarmonyOS 开发者, “轻量级智能穿戴应用开发”（DevEco 模板、手动签名、调测助手、错误码）: https://developer.huawei.com/consumer/cn/doc/lite-wearable-guides/lite-wearable-bpta-guide
- [S53] 华为 HarmonyOS 开发者, “Wearable和Lite Wearable穿戴设备真机调试和调测”（GT 2 API 5、GT 2 Pro API 6、旧华为手机依赖）: https://developer.huawei.com/consumer/cn/doc/doccenter-tools-faq/faqs-app-debugging-76
- [S54] 华为终端云社区, “【软件更新】HUAWEI WATCH GT 2 46mm 11.2.15.10版本发布说明（支持下载第三方应用）”（前置 1.2.13.62、中国区限制、应用市场）: https://cn.club.vmall.com/mhw/consumer/cn/community/mhwnews/thread/id_1000030611632
- [S55] 华为终端云社区, “GT 2/GT 2e更新升级后有哪些功能？”（第三方应用安装版本要求、中国区限制）: https://cn.club.vmall.com/mhw/consumer/cn/community/mhwnews/thread/id_1000030635964/
- [S56] 华为日本支持, “最新のウェアラブル端末ファームウェアバージョン一覧”（GT 2 46mm 11.2.17.6，2023-01-05；GT 2 Pro 11.2.11.6）: https://consumer.huawei.com/jp/support/content/ja-jp15937829/
- [S57] Huawei Central, “Huawei Watch GT 2 and GT 2 Pro getting January 2023 update in China”（11.2.17.6 / 11.0.17.6 与前置版本）: https://www.huaweicentral.com/huawei-watch-gt-2-and-gt-2-pro-getting-january-2023-update-in-china/
- [S58] HuaweiBlog, “[UPDATE]HUAWEI Watch GT 2 Update bringt einige Neuerungen”（`1.0.12.12` 24.22MB、`1.0.12.16/18/20`）: https://www.huaweiblog.de/news/huawei-watch-gt-2-update-bringt-einige-neuerungen
- [S59] HuaweiBlog, “HUAWEI.blog Watch GT2 (42 und 46 mm) erhält März-Update 2022”（`1.0.15.10` 77.02MB、DAN-B19/LTN-B19；评论区 42mm 故障与 GT 2e 海外版 AppGallery 回复）: https://www.huaweiblog.de/news/watch-gt2-erhaelt-maerz-update-2022
- [S60] Schmidtisblog, “Huawei Watch GT 2 Firmware-Update [LTN-B19 1.0.13.20]”（44.21MB）: https://www.schmidtisblog.de/huawei-watch-gt-2-firmware-update-ltn-b19-1-0-13-20-1648548/
- [S61] HuaweiBlog, “HUAWEI Watch GT 2 – Update Dezember 2021 ist da”（`11.0.14.90/68`、227MB/206MB、升级时长）: https://www.huaweiblog.de/news/huawei-watch-gt-2-update-dezember-2021
- [S62] HuaweiBlog, “Eigenes / Custom Watchface für die Watch GT 2 erstellen”（旧版中文 Health Beta + 中国区 ID、一表盘限制）: https://www.huaweiblog.de/news/eigenes-custom-watchface-huawei-watch-gt-2-erstellen-anleitung-howto-step-by-step
- [S63] 丫露空间, “华为手表GT2自定义表盘安装教程”（hw-wfdesigner 10.1.2.2、Health 10.0.1.021、撤销/同意主题服务）: https://www.yarluo.cn/post/357.html
- [S64] Faces4Watch, “How to install custom watch faces on Huawei Watch GT/GT2/GT3/GT4/GT5/GT6/FIT/Watch Series”（改版 Health、非华为手机、Gadgetbridge 替代）: https://faces4watch.com/download/how-to-install-custom-watch-faces-on-huawei-watch-gt-gt2-gt2e-gt2-pro-honor-watches
- [S65] 华为社区, “[Power On Your Wrist] installing custom WATCH FACES for GT/GT2/2E/2 PRO no need chinese ID”（改版 Health APK、Telegram 分发包）: https://consumer.huawei.com/en/community/details/topicId-160914
- [S66] cfroot.cn, “HUAWEI WATCH GT 2e(HCT-B19) 官方1.0.8.10固件升级包线刷包救砖包”（APK+bin，bin 需特殊模式）: https://www.cfroot.cn/thread-9952-1-1.html
- [S67] cfroot.cn, “HUAWEI WATCH GT 2 Pro(VID-B19)官方11.0.4.22固件刷机包升级包救砖包”（含 APK 与 bin，不含刷机工具）: https://www.cfroot.cn/thread-9145-1-1.html
- [S68] HalabTech Support, “Latona-B19” 固件列表（1.0.2.38 等）: https://support.halabtech.com/index.php?a=downloads&b=folder&id=72812
- [S69] iFixit, “Huawei Watch GT 2 (46 mm) Repair”: https://www.ifixit.com/Device/Huawei_Watch_GT_2_%2846_mm%29
- [S70] vrm24, “How to disassemble Huawei Watch GT2”（后盖螺丝/胶、电池排线、主板与显示排线）: https://vrm24.com/instructions/how-to-disassemble-huawei-watch-gt2
- [S71] BandBBS 米坛社区, “华为GT2怎么安装apk，急！”（GT2 不能装 APK、非 WearOS、刷其他系统不现实）: https://www.bandbbs.cn/threads/3834
- [S72] XDA, “Honor Magic Watch 2 Custom Face with root”（手机 root + Xposed/WatchFaceEnabler 路线）: https://xdaforums.com/t/honor-magic-watch-2-custom-face-with-root.4185415
- [S73] XDA, “Is it possible to add custom watch faces to honor magic watch 2?”（太极 MultipleFaces 经验）: https://xdaforums.com/t/is-it-possible-to-add-custom-watch-faces-to-honor-magic-watch-2.4039329
- [S74] GSMArena, “Honor MagicWatch 2 hands-on review”（与 GT 2 同代 Kirin A1/硬件、封闭系统）: https://www.gsmarena.com/honor_magicwatch_2_handson_review-news-40252.php
- [S75] 华为开发者问答, “Watch GT 2 Pro hap 安装失败”（GT 2 Pro 属 Lite Wearable，只支持 JS，不支持 Java）: https://developer.huawei.com/consumer/cn/forum/topic/0201415150516600425
- [S76] Android Authority, “Third-party apps are finally heading to HUAWEI smartwatches”（Fitify 首个 GT 2 Pro 海外第三方 Lite OS 应用）: https://www.androidauthority.com/huawei-smartwatches-third-party-apps-1203563
- [S77] Nuki Developers, “Nuki 3.0 Pro with Huawei Watch GT2 Pro”（Lite Wearable 缺少蓝牙等 API）: https://developer.nuki.io/t/nuki-3-0-pro-with-huawei-watch-gt2-pro/13957
- [S78] 华为开发者联盟, “为鸿蒙（HarmonyOS）运动表开发App”（GT 2 Pro 真机部署需 UDID、签名、调测助手，旧流程）: https://developer.huawei.com/consumer/cn/blog/topic/03729138651540214
- [S79] 华为支持, “Troubleshoot screen display issues on my HUAWEI band/watch”（强制重启、送修）: https://consumer.huawei.com/en/support/content/en-us00794762
- [S80] AsteroidOS issue #121, “Add support for Huawei Watch GT”（GT/GT2 与 Android Wear Huawei Watch 不同，因缺 pinout 无法移植）: https://github.com/AsteroidOS/asteroid/issues/121
- [S81] RootJunky, “Huawei Watch”（初代 Android Wear 华为 Watch 的 fastboot/recovery/root 指南）: https://rootjunky.com/miscellaneous/huawei-watch
- [S82] HuaweiBlog, “Watch GT 2 Firmware bringt neue Funktionen”（`LTN-B19 1.0.7.16`，约 40MB）: https://www.huaweiblog.de/news/watch-gt-2-firmware-update-mai-2020
- [S83] cfrom.cn, “HUAWEI WATCH GT 2(LTN-B19)官方1.0.3.62固件升级包线刷包救砖包”: https://cfrom.cn/thread-5249-1-1.html
- [S84] Huawei Central, “13.26 and 8.10 Huawei Watch GT 2 and GT 2e firmware rolling out”（GT 2 1.0.13.26，OTA 约 53.75 KB）: https://www.huaweicentral.com/huawei-watch-gt-2-and-gt-2e-receiving-new-13-26-and-8-10-firmware-update-global
- [S85] Gadgetbridge, `CHANGELOG.md`（0.79 支持 Honor Magic Watch 2；0.82.1 修复 Huawei Watch GT 连接）: https://github.com/Freeyourgadget/Gadgetbridge/blob/master/CHANGELOG.md
- [S86] HuaweiBlog, “HUAWEI Watch GT 2 Update mit Optimierungen”（`LTN-B19 1.0.2.38`；评论区 2020-01 用户反映 42mm 无法开机）: https://www.huaweiblog.de/news/huawei-watch-gt-2-update-mit-optimierungen
- [S87] 华为安全公告, “Security Notice - Technical Analysis Report on the Suspected Security Issue of HiSilicon Video Surveillance Chips Reported by Some Media”: https://www.huawei.com/en/psirt/security-notices/2020/huawei-sn-20200205-01-hisilicon-en
- [S88] OneClickRoot, “How to Root Huawei Watch GT 2”（仅通用规格与付费 root 宣传，无型号特定步骤）: https://oneclickroot.com/index.php/model/huawei-watch-gt-2

## 搜索记录

- **检索日期**：2026-12-15。
- **搜索引擎/平台**：Google 索引（websearch 工具）、GitHub API 与网页、Codeberg API 与网页、Huawei 官方支持/社区/开发者文档、4PDA（仅索引摘要，直接抓取被反机器人验证拦截）、XDA Forums、Reddit 索引摘要、BandBBS 米坛社区、HuaweiBlog、Schmidtisblog、HuaweiCentral、Notebookcheck、EEWorld、iFixit/vrm24、CSDN、Huawei 终端云社区、yarluo 博客、Faces4Watch、HalabTech、cfroot/cfrom。
- **关键词（中文）**：华为手表 GT2 固件 解包 bin.apk 刷机 救砖；华为 Watch GT2 变砖 卡logo 恢复；酷安 GT2 表盘 解包 hwt 修改 教程；GT2 更新后 无法开机 卡在logo 华为 手表 救砖；华为手表 GT2 自定义表盘安装教程；Lite Wearable GT2 HAP 安装 第三方应用；华为 Watch GT2 Pro 第三方应用；`"com.huawei.LTN-B19.firmware"`、`"Latona_mcu_bt_dsp_app"`。
- **关键词（英文）**：Huawei Watch GT2 LTN-B19 custom watchface firmware hack；Huawei Watch GT 2 firmware unpack repack .hwt tool github；Huawei Watch GT 2 teardown chipset SoC HiSilicon Kirin A1 STM32；Gadgetbridge Huawei Watch GT 2 support watchfaces firmware；Huawei Watch GT2 brick after update stuck boot logo reddit；Huawei Watch GT 2 custom watchface black screen frozen touchscreen；Huawei Watch GT 2 firmware region C432 C00 C05 version suffix；Huawei Watch GT 2 custom firmware root jailbreak；`"Watch GT 2" "Kirin A1" OR "HiSilicon" chip teardown`；`github "LTN-B19" OR "ltn_b19"`；Huawei Watch GT 2 firmware rollback downgrade。
- **关键词（俄文）**：4pda Huawei Watch GT 2 LTN-B19 прошивка；Huawei Watch GT 2 кастомная прошивка root взлом 4pda；habr Huawei Watch GT 2 прошивка watchface。
- **仓库元数据查询**：GitHub API `search/repositories` 与 `repos/{owner}/{repo}`；Codeberg API `/api/v1/repos/Freeyourgadget/Gadgetbridge` 与 releases。元数据显示到 2026-12-15。
- **未检索到的方向**：Gitee/GitLab 没有发现与 LTN-B19 相关的可复现破解仓库；Telegram 频道只作为表盘/改版 APK 的分发线索被社区帖子引用，未登录、未加入、未验证文件；YouTube 链接只作为蓝牙表盘安装教学引用，未观看视频或执行描述中的步骤。

## 未解问题与验证方法

1. **GT 2 的所有固件版本是否都走 BR/RFCOMM？**  
   已知 Gadgetbridge 维护者确认 GT 2 为蓝牙经典设备 [S7]，01luyicheng 给出 SDP UUID [S20]。验证：机主在 Android 打开 HCI snoop，复现一次配对与连接，确认 SDP 服务记录、RFCOMM channel 与帧流；再与旧固件日志对比。不要在未抓包前修改传输层。

2. **`cnoim` 的 1.0.13.20 包是否确为官方完整包？**  
   现有证据只有资产名、字节数、OpenGT 的二手读取；仓库本身有型号笔误且无 SHA256 [S32][S35]。验证：机主取得一份可追溯来源的包后计算 SHA256/MD5，对比 `filelist.xml` 与 `changelog.xml` 元数据；若未来能从自有 Health OTA 缓存获得同版本包，对比两者哈希/结构。无同源对照前结论只能是“候选包”。

3. **`.bin.apk` 的签名/安全启动校验是什么？**  
   OpenGT 的头分析未覆盖完整文件 [S35]；Gadgetbridge 贡献者只给出“华为私钥签名”的泛化说法 [S10]。验证：在隔离环境对合法获取的包做静态结构分析（组件表、哈希、可能签名块位置、压缩载荷头），与 GT 3 包比较格式；**不做改包上机试验**。想证明签名强制，只能依靠可信的公开研究或厂商文档，不能靠手表现场试错。

4. **LTN-B19 是否有可用的 SWD/UART/测试点或恢复模式？**  
   公开资料没有引脚图与模式说明；GT 1 研究也未找到 [S36]，XDA 称无 USB 数据 [S42]。验证：先买牺牲机，拆机拍照并量测可能的测试点；用只读调试器确认 STM32 的 debug/RDP 状态。若读保护开启或脚位不确定，停止，不尝试解除保护/短接 Flash。

5. **STM32L4R9 + 外部存储的分区、Bootloader 与固件槽位是什么？**  
   没有公开 dump 或分区表 [S36]。验证：只有在获得完整只读 dump（SWD 或外部 NAND 数据，且能处理 ECC/坏块）后，才能做静态固件分析；没有 dump 前所有“分区猜测”都只能标假设。

6. **全球版 LTN-B19 的哪个固件开始支持 HAP/应用市场？是否可通过合法更新获得？**  
   中国区 `11.2.15.10` 明确支持，海外版 GT 2e 客服回复不支持 AppGallery [S54][S59]。验证：直接检查机主 LTN-B19 的运动健康“设备 > 应用/应用市场”页面与设备设置，记录当前固件分支；不要为测试先刷中国区包。若没有入口，结论就是“当前设备当前固件不支持”。

7. **Lite Wearable API 5 在 LTN-B19 上实际能调用哪些能力？**  
   官方只给型号级 API 表 [S53]，社区开发者反馈 API 缺口 [S77]。验证：如果可以安装最小 HAP，逐项测试页面、点击、存储、传感器、后台/通知能力，记录失败错误码（31/40/47/10/15/16/30） [S52]。

8. **开源 HWT 工具在 LTN-B19 上是否安全？**  
   `hwt-gt2e` 只在 GT 2e 测试 [S22]，`lclpsoz` 只在 Fit 3 测试 [S28]，都没有 LTN-B19 真机证据。验证：先解析一张机主已有的官方 LTN-B19 表盘，记录 `description.xml` 的 `screen` 码、头字段、图片数、FAT 布局、总大小；再做一张只替换背景、总大小更小的表盘安装。出现黑屏/冻结立即强重启恢复，不继续同类实验 [S43]。

9. **GT 2 是否支持“天气字段驱动表盘”的动态显示？**  
   GT 1 的 OpenGT 已验证类似方案 [S34]；GT 2 天气服务在 `01luyicheng` 文档与 Gadgetbridge 代码里有命令定义，但表盘绑定字段与刷新时间未验证 [S21]。验证：先用 Gadgetbridge 推送天气并确认手表原生天气页更新，再做仅含温度文本/图片列表的表盘，记录刷新延迟、AOD 行为以及推送停止后的显示状态。

10. **参考客户端 `01luyicheng/huawei-gt2` 的连接密钥如何取得且如何避免泄漏？**  
    项目目前要求用户直接提供 16 字节 key，未实现账号 ID 派生 [S20][S21]；Gadgetbridge 首次配对时生成并保存随机密钥，官方 Health 的密钥材料与账号 ID 相关 [S12][S21]。验证：在只使用机主自有设备的条件下，先验证 Gadgetbridge 导出的 auth key 能否用于该客户端；密钥只存本地权限 600 文件，命令用环境变量/交互读取，日志全量脱敏；不要把账号 ID、key、MAC 写入仓库或 issue。

11. **从 `1.0.x` 升级到 `11.x` 的地区/版本决策由什么字段决定？**  
    公开记录显示中国区 `11.2.x` 与全球 `11.0.x` 并行，且有前置版本门槛 [S38][S54][S57]。验证：需要拿到两个分支的真实包做 `filelist.xml`/`changelog.xml` 与构建元数据比对，或在官方 Health 中记录同型号不同地区的推送路径；不要通过安装非本地区包试验。

12. **4PDA 固件附件与 `cfroot` 商业包中是否有可验证的完整包？**  
    直接访问 4PDA 受反机器人拦截，商业包需要登录/付费且无哈希 [S38][S66][S67][S83]。验证：本次按边界不登录、不下载；若未来要研究，只能由机主在遵守站点规则的前提下取得，计算哈希并先做静态比对，仍不能直接刷入。

13. **2026 年流传的改版 Health APK 内嵌模块具体做什么？**  
    目前只知是 LSPatch + 未知 2.3MB Xposed 模块并保留华为签名 [S28]。验证：不建议在常用手机上安装运行；若要研究，只能在隔离无账号设备上做静态解包与权限/网络行为分析，不上网登录账号。优先级应低于 Gadgetbridge/开源 HWT 路线。

## 机主可做的实机确认清单

### A. 不需要拆机

| 项目 | 目的 | 机主操作 | 风险与注意 |
|---|---|---|---|
| A1. 记录设备身份与当前固件 | 建立所有实验的基线，判断地区/分支 | 在手表“设置 > 关于/系统菜单”拍照记录型号（应为 LTN-B19）、完整版本号（如 11.0.17.6）、购买地区；在手机运动健康设备页记录版本与是否有应用市场入口 | 无操作风险；设备序列号、蓝牙 MAC、账号 ID 不写入仓库；先不要点固件更新，因为官方不支持回退 [S46] |
| A2. 准备官方数据备份 | 防止配对切换/恢复出厂丢失历史健康数据 | 在运动健康首页下拉同步；记录已同步的历史数据范围；不要删除手表配对记录 | 恢复出厂不会清除已上传 Health 的历史数据，但会清除未同步数据、交通卡/门禁卡 [S46]；不做云账号凭据导出到仓库 |
| A3. Gadgetbridge 基线配对与功能矩阵 | 验证 LTN-B19 在本固件上的连接、通知、天气、表盘安装 | 使用 Codeberg/F-Droid 的最新 Gadgetbridge；先用不加复位的配对流程（若需在 Health 与 GB 间切换，准备账号 ID，不在公开处粘贴）；配对失败时试设备设置里的“关闭 Encryption”；记录已支持/失败功能 | 切换官方 Health/GB 可能遇到 “Authentication key negotiation failed”，处理不当需恢复出厂 [S6][S12]；老固件 1.0.11.38 优先尝试关闭 Encryption [S6][S8]；日志脱敏后交回 |
| A4. 被动蓝牙日志（HCI snoop） | 证明 GT 2 走经典蓝牙 RFCOMM，记录 LPv2 实帧 | 在机主 Android 开发者选项启用“蓝牙 HCI snoop 日志”，重启手机，复现一次 GB 连接、读取电量、同步时间；把 btsnoop 导出到本机 `local/`，用 Wireshark 查看 SDP/RFCOMM 方向 | 文件含蓝牙地址、设备名、配对材料/会话内容；只在本地离线分析，绝不原样提交；不要用抓到的会话做重放 |
| A5. 安装一张自建简单表盘 | 验证 HWT 构建/安装链与 LTN-B19 兼容性 | 先独立分析一张机主已有的官方 LTN-B19 `.hwt`（只读）；用只替换背景、缩小体积的版本做测试；确认表盘在手表上显示、时间更新、触摸切换正常 | 可能黑屏/冻结；操作前满电、备份；若异常，长按上键 15–20 秒并多次重启回到预装表盘，再恢复出厂 [S43][S79]；不要装 Termoe 模板、来源不明表盘或多控件表盘 [S23][S43] |
| A6. 测试动态天气/通知显示 | 判断无 root 的动态表盘路线是否可行 | 在 Gadgetbridge 中启用天气并刷新；在标准天气页确认温度更新；若 A5 成功，再试绑定天气字段的表盘，记录刷新延迟与停止推送后的行为 | 只覆盖表盘天气显示，不改系统；若连接不稳，先解决 Gadgetbridge 重连/加密，不要反复发异常包 [S14] |
| A7. 只读检查 Lite Wearable 入口 | 确认全球版 LTN-B19 是否具备 HAP/应用市场能力 | 在运动健康设备页查看是否有“应用/应用市场”；把手表连到一台旧华为手机，安装“应用调测助手”，看是否能识别手表并显示 UDID（不安装任何 HAP 前先只读确认） | 查看阶段风险低；UDID 属设备标识不要公开；若入口需要改刷中国区固件才出现，停止，不在主力机上为测试而刷机 [S53][S54] |
| A8. 记录恢复按键行为（仅已知安全操作） | 确认官方强制重启/关机流程在本机有效 | 需要时用官方说明的长按上键强制重启（通用支持页为 12 秒以上）；正常路径用设置里的重启/关机 | 不要盲试未知组合键，不要进入不清楚的工程/清除菜单；恢复出厂会清数据并移除交通卡/门禁卡 [S46][S79] |
| A9. 保存一份现有健康/设置信息 | 为后续 HAP/协议实验建立对照 | 记录当前表盘列表、已装应用（若有）、闹钟、通知权限、天气数据源、存储剩余空间（若界面可见） | 不导出含个人信息的数据库到公开仓库；截图先裁剪账号信息 |

### B. 需要拆机

> 以下项目只建议在**牺牲机/备用机**上进行；主力 LTN-B19 不拆。拆机需机主本人执行，先阅读维修指南与断电操作。拆机会破坏防水、可能损伤排线与电池，并失去保修。[S69][S70]

| 项目 | 目的 | 机主操作 | 风险与停止条件 |
|---|---|---|---|
| B1. 购买并登记牺牲机 | 允许失败，不影响日常使用的主力机 | 买一台同型号（优先 LTN-B19 46mm）二手/故障机，先记录其外观、版本、是否能开机；拍照记录拆前状态 | 不要用唯一一台手表；不要买来路不明的“工程机/主板”当作已知正常样本 |
| B2. 按维修指南拆后盖与主板 | 获取真实主板布局、芯片与测试点 | 按 iFixit/vrm24 的步骤：断电、T2 螺丝、加热后盖、避免拉扯电池排线；拍照主板正反面、屏蔽罩、排线座、螺丝与天线 | 后盖有胶和防水圈，电池/传感器在背面并通过短排线连接；不要用金属工具撬电池；若排线粘连/电池鼓包立即停 [S69][S70] |
| B3. 核对芯片丝印 | 确认与公开拆解一致（STM32L4R9、Hi1132、存储、GNSS、NFC 等） | 用放大镜/显微镜拍 STM32L4R9、Hi1132（Kirin A1）及存储芯片的完整丝印，记录封装与板号 | 仅目视，不刮/不加热芯片；丝印不清不要猜型号，不要按 GT 1/GT 2 Pro 的 BOM 直接认定 |
| B4. 查找 SWD/UART/BOOT0/NRST 候选测试点 | 判断是否存在无创调试路径 | 主板断电后用万用表测候选焊盘对地阻值/连通性；对照 STM32L4R9 引脚定义做**非通电**连通性表；拍高清局部照片并标注 | 不要在通电状态短接未知焊盘；不要用探针乱戳屏蔽罩下元件；无原理图时只记录，不贸然上电探测 |
| B5. 只读调试器识别（如果 B4 找到可靠焊盘） | 读取 STM32 IDCODE/调试状态，判断 RDP 保护等级 | 只连接 SWD 必要线（VREF/GND/SWCLK/SWDIO），用 OpenOCD/ST-Link 做只读识别；先不连电池以外的电源，按板级电压确认 VREF；记录读到的 IDCODE 与保护错误 | 只读也可能复位/暂停 MCU；禁止写 option bytes、擦除、解除 RDP1、写 Flash；RDP2/读保护未知视为锁定并停止 [S36] |
| B6. 外部 NAND 读取（暂缓，需单独立项） | 若内部 Flash 无法读，尝试拿外部存储镜像 | 仅在确认 NAND 型号、供电、ECC/坏块处理与脱焊/在板读取方案后，由有返修经验的人执行；读取后离线校验坏块与文件系统 | 在板读取可能干扰启动、烧 IO；脱焊会破坏主板；NAND 不含完整 MCU 内部 Flash，不能替代全片备份；没有明确研究问题前不做 |
| B7. 建立“停止/回退”规则 | 防止为了验证而毁掉样本 | 预先写下：哪些操作禁止（option bytes、RDP 降级、写 Flash）、什么现象停止（读保护报错、无法识别、供电异常）、谁来做硬件操作 | 机主本人执行硬件操作；任何写入类实验都必须在完成只读 dump、验证恢复链并另立授权后进行 |

---

**本笔记的下一步**：先完成路线 1 与路线 3 的只读/可回退验证，产出一份可脱敏的 Gadgetbridge 配对日志与一张经机主验证的 LTN-B19 自建表盘；路线 2 需机主提供一份合法获取的固件包到 `local/` 并记录 SHA256 后，再决定是否推进到静态签名/分区分析。
