# 硬件资源调研 — HUAWEI WATCH GT2-70C（LTN-B19）

> 调研日期：2026-12-15
> 范围：公开资料调研（官网、手册、认证、拆解、评测、论坛），未接触实机。
> 来源标注：**官方**＝华为官网/华为文档；**实测**＝拆解或实测文章；**社区转述**＝论坛/评测/媒体转述；**推测**＝本人推断；**未验证**＝目前找不到可靠来源。
>
> **机主实机确认（2026-12-15 晚更新）**：型号 `LTN-B19`、外观与配件已确认；本机 MAC 末 3 位十六进制为 `70C`，证实 “GT2-70C” 是蓝牙设备名/MAC 后缀而非型号；系统无 NFC 入口，推测定为无 NFC 变体；“其他功能”按机主指示默认正常；手机端 App 已卸载，固件/App 版本未记录。详见 `data/device-verification.md`。下文为调研当时原文，标注“待确认”的项部分已由上条更新。

## 0. 先给结论

1. **型号对应**：`LTN-B19` = **HUAWEI WATCH GT 2 46mm**（内部代号 Latona；46mm 的 Sport / Classic / Elite 等款式都用 LTN-B19）。`DAN-B19` = 42mm（Diana）。来源：华为官网支持页型号列表（LTN-B19 → WATCH GT 2 46mm，DAN-B19 → 42mm）[HUAWEI Support - 华为智慧屏运动健康App支持哪些穿戴与器械](https://consumer.huawei.com/cn/support/content/zh-cn16089168/)、[HUAWEI Support - HUAWEI WATCH GT 2 Repair and Service](https://consumer.huawei.com/en/support/wearables/watch-gt2)、[HUAWEI Support - Viewing the Bluetooth name and MAC address](https://consumer.huawei.com/sg/support/content/en-gb00736852/)（产品名含 `latona-b19p` / `diana-b19p`）。（官方）
2. **“GT2-70C”是什么**：公开渠道检索不到 “GT2-70C” 这个完整型号。最可能的解释是：**“70C” 是蓝牙设备名后缀，取手表 MAC 地址后三位**，不是尺寸/配置型号。华为 FAQ 明确写蓝牙设备名为 `HUAWEI WATCH GT 2-xxx`[HUAWEI Support - HUAWEI WATCH GT 2 FAQ](https://consumer.huawei.com/ph/support/content/en-us00766303/)（官方）；中文实测文写 “蓝牙名称：HUAWEI WATCH GT 2-XXX，其中 XXX 为手表 MAC 地址后三位字母”[codoon - 华为Watch GT 2 中国“芯”与国际范儿的完美结合](https://www.codoon.com/blog/-oe0l54JLuA%3D)（社区转述）；德文博客评论区有用户贴出设备名 `Huawei watch gt2-02a`、型号 `Dan-b19`[HUAWEI.blog - HUAWEI Watch GT2 erhält Firmware-Update 评论区](https://www.huaweiblog.de/news/huawei-watch-gt2-erhaelt-firmware-update/)（社区转述）。**仍待机主用实机/盒标核对**（见文末清单）。
3. **核心配置（46mm / LTN-B19）**：HiSilicon 麒麟 A1（Hi1132）+ STMicroelectronics STM32L4R9 双芯片；32MB RAM + 4GB ROM；1.39" AMOLED 454×454；455mAh；GPS/GLONASS/Galileo；BT 5.1 BLE/BR/EDR；**无 Wi-Fi、无蜂窝/eSIM**；NFC 仅中国版（且有 NFC 功能仅 46mm 中国版）；5ATM；2 针磁吸充电，无无线充电；46mm 有扬声器+麦克风，42mm 没有。
4. **内部结构**：双主板 + 心率板，后盖集成电池/麦克风/扬声器/传感器/振动器；电池与心率板为**焊盘焊接**（非 BTB），更换电池需要脱焊。四颗 Torx T2 螺丝开背盖，之后是 Phillips #00。

---

## 1. 官方规格与型号识别

### 1.1 产品名、型号、尺寸

| 项目 | 46mm（本机：LTN-B19） | 42mm（对照：DAN-B19） | 来源与类型 |
|---|---|---|---|
| 产品名 | HUAWEI WATCH GT 2（46mm） | HUAWEI WATCH GT 2（42mm） | 华为官网支持页与下载列表（官方）[HUAWEI Support](https://consumer.huawei.com/my/support/wearables/watch-gt2/) |
| 型号 | LTN-B19（海外部分渠道写作 LTN-B19V） | DAN-B19 | 华为官网支持列表（官方）[HUAWEI Support](https://consumer.huawei.com/cn/support/content/zh-cn16089168/)；vrm24 拆解页写 “LTN-B19V”[vrm24](https://vrm24.com/instructions/how-to-disassemble-huawei-watch-gt2)（实测/维修） |
| 代号 | Latona | Diana | 华为支持页产品名 `latona-b19p`/`diana-b19p`（官方）[HUAWEI Support](https://consumer.huawei.com/sg/support/content/en-gb00736852/)；媒体文章 [winfuture](https://winfuture.de/news,111005.html)（社区转述） |
| 尺寸 | 45.9 × 45.9 × 10.7 mm | 41.8 × 41.8 × 9.4 mm | 华为官网规格 [HUAWEI Canada - Specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/)（官方） |
| 重量（不含表带） | 约 41g | 约 29g | 同上（官方） |
| 材质 | 金属 + 塑胶 | 金属 + 塑胶 | 华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) |
| 表带 | 22mm，适配腕围 140–210mm | 20mm，适配腕围 130–200mm（运动款）/130–190mm | 同上（官方） |
| 按键 | 2 个：电源键、功能键 | 2 个 | 同上（官方） |
| 工作温度 | −10℃ ~ +45℃ | 同左 | 同上（官方） |

> 备注：`LTN-B19` 的 “LTN”/Latona 对应 46mm，这一映射在 iFixit、GSMArena、华为 FAQ 三处一致（见 §5 交叉核验）。42mm 的 iFixit 页面写 RAM 32MB，与华为官方 16MB 冲突，以华为官方为准（见 §5）。

### 1.2 屏幕、电池、存储

| 项目 | LTN-B19（46mm） | 来源与类型 |
|---|---|---|
| 屏幕 | 1.39 英寸 AMOLED 彩色圆屏，454×454，326 PPI，全屏触摸 | 华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)；华为加拿大规格（官方）[specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/) |
| 电池容量 | 455mAh，典型续航 14 天；GPS 连续运动 30 小时；本地音乐 24 小时；蓝牙通话 10 小时 | 华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) |
| 电池形态 | 不可拆 Li-Ion，位于后盖内；型号丝印 `HB472023ECW`（拆解照片记录） | vrm24 拆解步骤（维修实测）[vrm24](https://vrm24.com/instructions/how-to-disassemble-huawei-watch-gt2)；iFixit 指出电池焊死、不可更换（维修社区实测）[iFixit Answers](https://www.ifixit.com/Answers/View/684558/How+to+replacement+battery) |
| 存储 | 内部 ROM 4GB，内部 RAM 32MB；用户可用约 2.1–2.2GB | 华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)；GSMArena 评测（社区转述）[GSMArena review](https://www.gsmarena.com/huawei_watch_gt_2_review-news-40339.php)；Android Authority（社区转述）[Android Authority](https://www.androidauthority.com/huawei-watch-gt-2-review-1031139/) |
| 充电 | 磁吸顶针充电口（2 针），充电器要求 5V 0.5A/1A/1.5A/2A；25℃ 下 ≤2 小时充满 | 华为官网规格（官方）[Huawei Global Specs（Wayback）](https://web.archive.org/web/2020/https://consumer.huawei.com/en/wearables/watch-gt2/specs/)；华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) |
| 无线充电 | **不支持**（仅有 2 针触点磁吸底座；GT2 Pro 才支持无线充电） | GSMArena 评测（社区转述）[GSMArena review](https://www.gsmarena.com/huawei_watch_gt_2_review-news-40339.php)；PhoneArena 评测（社区转述）[PhoneArena](https://www.phonearena.com/reviews/Huawei-Watch-GT2-Review_id4751)；GT2 Pro 拆解对照（实测）[OFweek](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html) |

### 1.3 传感器

官方列出的传感器（46mm 与 42mm 相同）：
- 加速度传感器
- 陀螺仪传感器
- 地磁传感器（电子罗盘）
- 光学心率传感器（支持心率、血氧 SpO2；游泳模式下支持水下心率监测，见使用指南）
- 环境光传感器
- 气压传感器（气压/海拔）
- 电容传感器（佩戴检测）

来源：华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)、华为加拿大规格（官方）[specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/)。具体传感器 IC 丝印未见公开资料（见 §2.4）。

### 1.4 定位、蓝牙、NFC、Wi-Fi、蜂窝

| 项目 | 情况 | 来源与类型 |
|---|---|---|
| GNSS | 官方中文规格写 “GPS+北斗”；官方 FAQ 写 “GPS 和 GLONASS”；海外评测与 GSMArena 写 GPS + GLONASS + GALILEO；不支持网络辅助定位 | 华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)；华为 FAQ（官方）[en-us00766303](https://consumer.huawei.com/ph/support/content/en-us00766303/)；GSMArena（社区转述）[GSMArena](https://www.gsmarena.com/huawei_watch_gt_2-9888.php)；4PDA 评测写 GPS/ГЛОНАСС/GALILEO（社区转述）[4PDA review](https://4pda.to/2019/10/04/362434/) |
| 蓝牙 | BT 5.1，支持 BLE / BR / EDR，2.4GHz；支持连接蓝牙耳机 | 华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) |
| Wi-Fi | **不支持**（官方规格未列 Wi-Fi；评测确认无 Wi-Fi） | 华为规格（官方）[specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/)；GSMArena 评测（社区转述）[review](https://www.gsmarena.com/huawei_watch_gt_2_review-news-40339.php)；Android Authority（社区转述）[review](https://www.androidauthority.com/huawei-watch-gt-2-review-1031139/)；XDA 文章表格误写 Wi-Fi（冲突，见 §5） |
| 蜂窝 / eSIM | **无**，不支持 SIM/eSIM，不能独立通话；蓝牙通话依赖手机 | GSMArena 规格表（社区转述）[GSMArena specs](https://www.gsmarena.com/huawei_watch_gt_2-9888.php)；官方规格无蜂窝项（官方）[specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/)；geardiary 评测（社区转述）[geardiary](https://geardiary.com/2019/12/02/huawei-watch-gt-2-review) |
| NFC | **仅中国版 + 仅 46mm**：中国版 46mm 支持门禁卡、NFC 公交支付（42mm 中国版两项均不支持）；海外版无 NFC；支付宝扫码支付为屏幕扫码，不等于 NFC | 华为官网中文对比页（官方，46mm 门禁卡 √、NFC公交支付 √；42mm ×）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)；GSMArena “NFC Yes (China only)”（社区转述）[GSMArena specs](https://www.gsmarena.com/huawei_watch_gt_2-9888.php)；Android Authority 确认海外无 NFC（社区转述）[review](https://www.androidauthority.com/huawei-watch-gt-2-review-1031139/) |
| 麦克风 / 扬声器 | 46mm 支持；42mm 不支持 | 华为官网中文对比页（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) |

### 1.5 防护、兼容系统、包装

- 防水：**5ATM**（50 米，ISO 22810:2010），可游泳，不可潜水/高速水流。来源：华为官网规格（官方）[Huawei Global Specs](https://web.archive.org/web/2020/https://consumer.huawei.com/en/wearables/watch-gt2/specs/)。
- 兼容系统：**Android 4.4 及以上、iOS 9.0 及以上**（华为全球规格/FAQ）；华为中文对比页当前写 Android 6.0 及以上，存在版本表述差异（官方文档更新不同步）。来源：[HUAWEI FAQ](https://consumer.huawei.com/ph/support/content/en-us00766303/)、[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)。
- 包装：手表 ×1、充电底座 ×1、充电线 ×1、说明书/安全信息/保修卡；46mm Elite 额外含螺丝刀。充电底座为 USB-C 接口（充电线 USB-A 转 USB-C）。来源：华为加拿大规格（官方）[specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/)；Notebookcheck 开箱（社区转述）[Notebookcheck](https://www.notebookcheck.net/Huawei-Watch-GT-2-Smartwatch-Review-Stupendously-smart-but-buggy.439541.0.html)。
- 中文使用指南：文档版本 01，2019-10-23，适用 LTN-B19 & DAN-B19（官方文档镜像）[HUAWEI WATCH GT2 使用指南（LTN-B19&DAN-B19）](http://app.mydigi.net/manualdown/soft/HUAWEI%20WATCH%20GT2%20%20%E4%BD%BF%E7%94%A8%E6%8C%87%E5%8D%97-(LTN-B19&DAN-B19_01_ZH).pdf)；英文 User Guide Issue 01 2019-11-20（官方文档镜像）[User Guide-(01,en-us)](https://m.media-amazon.com/images/I/B19az5TcNRS.pdf)。

---

## 2. SoC 与内部架构

### 2.1 主芯片：HiSilicon 麒麟 A1（Hi1132）+ STM32L4R9

- **麒麟 A1 = HiSilicon Hi1132**：可穿戴芯片，BT/BLE 双模 5.1，356 MHz 音频处理器，Cortex-M7，支持等时双通道传输；媒体称封装尺寸约 4.3×4.4mm。来源：Wikipedia HiSilicon 条目（社区转述）[HiSilicon](https://en.wikipedia.org/wiki/HiSilicon)；Notebookcheck 规格表写 “Kirin A1 (Hi 1132)”（社区转述）[Notebookcheck](https://www.notebookcheck.net/Huawei-Watch-GT-2-Smartwatch-Review-Stupendously-smart-but-buggy.439541.0.html)；TechInsights 对 Hi1132 裸片做分析（实测，付费报告简介）[TechInsights BFR-1911-801](https://techinsights.com/products/bfr-1911-801)。
- **STM32L4R9**：STMicroelectronics 超低功耗 ARM Cortex-M4 MCU。TechInsights 对 **DAN-B19（42mm）** 的拆解报告摘要明确写：基于 STMicroelectronics **STM32L4R9ZI** + HiSilicon **Hi1132GFCV110** 蓝牙 5.1 SoC（实测/付费报告摘要）[TechInsights DDT-2001-803](https://www.techinsights.com/products/ddt-2001-803)。
- **46mm 实测拆解**：eWiseTech 对 WATCH GT 2（1.39"、454×454、32MB+4GB、455mAh，即 46mm）拆解，配置表写 “SoC：海思麒麟 A1｜Cortex-M7 处理器”，并指出 “GT2 增加了一块主板（主板二）”。[电子发烧友 - E拆解：多了麒麟A1，华为WATCH GT 2仅仅只是提高续航？](https://5g.elecfans.com/d/1143031.html)（实测）
- **GT2 Pro（VID-B19）拆解**列出 Hi1132（麒麟A1）+ STM32L4R9（Cortex-M4）同时存在，可作为 GT2 双芯架构的交叉证据。[OFweek - 拆解揭秘华为WATCH GT2 Pro内部有哪些升级？](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html)（实测）
- **提示**：eWiseTech 把 “麒麟 A1” 直接标成 Cortex-M7；TechInsights 在 42mm 上识别出 STM32L4R9（Cortex-M4）。两者并不矛盾：Hi1132 内含 Cortex-M7 与蓝牙/音频单元，STM32L4R9 为另一颗 MCU。**推测**：GT2 为 “Hi1132 负责蓝牙/音频 + STM32L4R9 负责应用/传感器” 的双芯片架构；46mm 是否与 42mm 完全相同，需实机看丝印确认（未验证）。

### 2.2 存储

- 官方：46mm = 32MB RAM + 4GB ROM；42mm = 16MB RAM + 4GB ROM（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)。
- GT2 Pro 拆解可作器件参考（非 46mm 直接证据）：2 颗 AP Memory RAM、MXIC Flash、Toshiba **THGBMNG5D1LBAIK** 4GB 闪存、X-Powers **AC107** 音频 ADC。[OFweek GT2 Pro 拆解](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html)（实测）；英文转载 [EEWorld](https://en.eeworld.com.cn/news/qrs/eic530011.html)。
- **LTN-B19 的 RAM/Flash 具体芯片型号与丝印：未验证**。需拆机拍照或查 eWiseTech 付费搜库。

### 2.3 GNSS / 射频

- TechInsights 的 Sony **CXD5605** 报告写明该裸片取自 Huawei Watch GT 2；GT2 Pro 拆解列出 Sony **S4LP173** GNSS 接收芯片。[TechInsights - Sony CXD5605 GNSS Receive Basic Floorplan Analysis](https://www.techinsights.com/products/bfr-2001-806)（实测）；[OFweek GT2 Pro 拆解](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html)（实测）。
- 蓝牙/2.4GHz 射频由 Hi1132 承担；天线为内置天线（表壳/后盖内 FPC 或弹片）。具体天线位置与走线：未验证。
- **LTN-B19 是否同样使用 Sony CXD5605/S4LP173：未验证**（42mm 与 Pro 的证据可迁移，46mm 需看丝印确认）。

### 2.4 传感器与电源管理

- 官方只列传感器类别（见 §1.3），未公布 IC 型号。
- GT1（FTN-B19）拆解可作代际参考：ST **LSM6DSL**（加速度+陀螺）、AKM **AK09918** 电子罗盘、Broadcom **BCM47752** GNSS、NXP **PN80T** NFC、Toshiba **TC58CYG0S3H**。

  来源：[OFweek - E拆解：为都市探索者而生的HUAWEI WATCH GT](https://wearable.ofweek.com/2019-08/ART-8500-5006-30402982.html)（实测）。**这些是 GT1 的芯片，不能直接当作 GT2 的配置。**
- GT2 Pro（VID-B19）拆解：ST 陀螺仪+加速度计（型号未在文中写出）、ST **ST54H** NFC 控制芯片、AKM **AK09918** 电子罗盘、X-Powers **AC107** 音频 ADC。[OFweek GT2 Pro 拆解](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html)（实测）。**可迁移性：同代同系列，可能沿用 AK09918/ST54H/ST IMU，但 LTN-B19 未验证。**
- 电源管理：公开资料没有 GT2 的 PMIC 型号与电池管理系统细节。已知事实：电池为单节 Li-Po 3.82V（替换电池标注 3.82V）[eazybattery](https://eazybattery.com/item/2671)（社区转述/商家）；仅 5V 有线磁吸充电，无无线充电线圈（见 §3）[GSMArena review](https://www.gsmarena.com/huawei_watch_gt_2_review-news-40339.php)。**PMIC 型号、充电 IC：未验证**。

---

## 3. 拆解与硬件接口

### 3.1 公开拆解资料

- **iFixit（46mm）**：设备页、主板/子板更换指南（19 步）、开盖技巧、屏幕更换指南、电池问答。[iFixit 设备页](https://www.ifixit.com/Device/Huawei_Watch_GT_2_%2846_mm%29)、[主板&子板更换指南](https://www.ifixit.com/Guide/Huawei+Watch+GT+2+(46+mm)+Motherboard+&+Daughterboard+Replacement/138371)、[电池问答](https://www.ifixit.com/Answers/View/684558/How+to+replacement+battery)（实测/维修）
- **iFixit（42mm）**：主板更换指南，可对比结构。[42mm 主板更换](https://www.ifixit.com/Guide/Huawei+Watch+GT+2+(42+mm)+Motherboard+Replacement/141060)（实测）
- **vrm24（LTN-B19/DAN-B19）**：图文拆解 11 步，记录螺丝规格、电池型号、排线连接。[vrm24 - How to disassemble Huawei Watch GT2](https://vrm24.com/instructions/how-to-disassemble-huawei-watch-gt2)（维修实测）；LTN-B19V 换屏文章 [vrm24 换屏](https://vrm24.com/ru/blog/smartchasy-huawei-watch-gt2-model-ltn-b19v-46-mm-net-izobrazheniya-posle-popadaniya-vlagi/)（维修实测）
- **eWiseTech（46mm）**：完整拆解记录，含双主板、心率板、防水泡棉/胶圈、电池焊接方式。[电子发烧友 - E拆解](https://5g.elecfans.com/d/1143031.html)（实测）
- **TechInsights（DAN-B19 / 器件）**：付费深度拆解，摘要给出 STM32L4R9ZI + Hi1132GFCV110。[TechInsights DDT-2001-803](https://www.techinsights.com/products/ddt-2001-803)（付费实测）
- **视频**：`HUAWEI WATCH GT2 46 mm Latona Disassembly and Assembly Video`（YouTube，标题即 46mm/Latona）[YouTube](https://www.youtube.com/watch?v=WOjW_lD8KdU)；屏幕维修拆机视频 [YouTube](https://www.youtube.com/watch?v=eXqTOMwEu0Q)。（社区实测）
- **俄罗斯维修/论坛**：4PDA 评测、GT2 讨论帖、GT2 固件帖；mobile-review 拆机换 NFC 卡文章。[4PDA 评测](https://4pda.to/2019/10/04/362434/)、[4PDA 讨论](https://4pda.to/forum/index.php?showtopic=967235)、[4PDA 固件](https://4pda.to/forum/index.php?showtopic=1039071)、[mobile-review](https://mobile-review.com/all/articles/misc/uchim-oplate-huawei-watch-gt2/)（社区）

### 3.2 机械结构与拆解顺序（46mm）

综合 iFixit / vrm24 / eWiseTech：

1. **拆表带** → **关机**。
2. 拧下背面 **4 颗 Torx T2 螺丝**（iFixit 记录长 3.7mm；vrm24 写 T2）。后盖通过塑料卡扣固定，从顶部**中间扬声器开孔**处插入撬片撬开（iFixit）；vrm24 建议轻微加热。**注意：后盖与主板仍有短排线相连，不要直接扯下。**
3. 拧下 **2 颗 Phillips #00 螺丝**（iFixit 记录长 2.3mm；vrm24 写 #000，规格表述差异），取下盖住多功能排线的金属屏蔽罩，断开**后盖多功能排线**（含电池、心率板等）。
4. 断开主板到侧键/按键板的排线，取下**上层小板（子板/daughterboard）**。
5. 移除压住显示排线的金属支架（有倒钩，需撬起；iFixit 提到此步较难），断开**屏幕排线（宽）**和**触摸排线（窄）**两个独立 BTB；拧下 **3 颗 Phillips #00 螺丝**，取出**下层主板**。
6. 屏幕用胶粘在表壳上，需加热 + 撬片分离（vrm24 记录约 60℃，加热台）；屏幕 FPC 上有绝缘胶带与导电布。
7. 后盖内侧集成：**电池、麦克风、扬声器、心率/传感器板、振动器、气压传感器**及保护支架；eWiseTech 记录所有 BTB 都有保护盖、麦克风点胶、扬声器白色胶圈、表壳四周防水胶圈。

来源：[iFixit 主板更换](https://www.ifixit.com/Guide/Huawei+Watch+GT+2+(46+mm)+Motherboard+&+Daughterboard+Replacement/138371)（实测）、[vrm24](https://vrm24.com/instructions/how-to-disassemble-huawei-watch-gt2)（实测）、[电子发烧友 eWiseTech](https://5g.elecfans.com/d/1143031.html)（实测）。

### 3.3 电池与排线

- 电池位于**后盖**，通过底部黑色双面胶 + 四周白色胶固定；eWiseTech 记录：**GT2 把电池与心率板的连接从上一代的 BTB 接口改为焊盘焊接**，焊点上有透明胶保护。iFixit 社区答案同样确认 “battery is soldered on / connections are SOLDERED”。[电子发烧友 eWiseTech](https://5g.elecfans.com/d/1143031.html)（实测）；[iFixit Answers](https://www.ifixit.com/Answers/View/684558/How+to+replacement+battery)（维修社区）
- 拆解记录的电池丝印：`HB472023ECW`（vrm24 拆解 46mm/LTN-B19 页）。[vrm24](https://vrm24.com/instructions/how-to-disassemble-huawei-watch-gt2)（实测）
- 替换电池商家信息存在**冲突**：`HB472023ECW` 被标 455mAh/3.82V [batteryforpc](https://batteryforpc.co.uk/huawei-battery-HB472023ECW-p1778752.htm)、[eazybattery](https://eazybattery.com/item/2671)，也有商家把 `HB472023ECW` 标成 42mm 的 215mAh [topbattery](https://topbattery.co.uk/product/battery-for-huawei-watch-gt-2-42mmfreebuds-4i-charging-casehb472023ecw-sl90563-1)，且常与 `HB532729ECW` 并列。[eazybattery](https://eazybattery.com/item/2671)（社区转述/商家，未验证，需实机看电池丝印与容量）
- 后盖排线：从后盖经 BTB 连到子板/主板；eWiseTech 拆解显示心率板与软板之间也是**焊点连接**而非连接器（[电子发烧友](https://5g.elecfans.com/d/1143031.html)）。

### 3.4 扬声器、麦克风、无线充电线圈、eSIM、NFC

- **扬声器 + 麦克风**：46mm 有，开孔在表壳侧面/顶部（iFixit 拆解从顶部中间扬声器孔撬后盖；媒体评测提到底壳两侧开孔）。[iFixit 指南](https://www.ifixit.com/Guide/Huawei+Watch+GT+2+(46+mm)+Motherboard+&+Daughterboard+Replacement/138371)（实测）；[砍柴网评测](http://news.ikanchai.com/2019/1101/317398.shtml)（社区转述）。42mm 无麦克风/扬声器（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)。
- **无线充电线圈**：GT2 **没有**；采用后盖 2 个金属触点（pogo pin）磁吸顶针充电。GSMArena 评测明确 “you can't charge the Watch GT 2 wirelessly… aligns magnetically with the pogo pins”；Android Authority 确认 “doesn't also charge over the Qi standard”；GT2 Pro 拆解才有无线充电（且 NFC 线圈藏在屏幕排线内）。[GSMArena review](https://www.gsmarena.com/huawei_watch_gt_2_review-news-40339.php)（社区转述/实测）；[Android Authority](https://www.androidauthority.com/huawei-watch-gt-2-review-1031139/)（社区转述）；[OFweek GT2 Pro 拆解](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html)（实测）
- **eSIM**：无。GSMArena 规格表 SIM = No、Network = No cellular connectivity；华为官方规格无蜂窝[eSIM 支持列表仅针对 Watch 3/4 等系列，不含 GT 2 系列]。[GSMArena specs](https://www.gsmarena.com/huawei_watch_gt_2-9888.php)（社区转述）；[HUAWEI Support - Specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/)（官方）
- **NFC**：中国版 46mm 支持门禁卡/NFC 公交支付（官方中文对比页）；海外版无 NFC（Android Authority 向华为确认）。GT2 Pro 拆解有 ST54H NFC 控制芯片，但 GT2 46mm 的 NFC 芯片型号与线圈位置**无公开照片证据（未验证）**。[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)（官方）；[Android Authority](https://www.androidauthority.com/huawei-watch-gt-2-review-1031139/)（社区转述）；[OFweek GT2 Pro](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html)（实测）

### 3.5 测试点 / 调试接口（UART / JTAG / SWD / SPI）

- **未验证**：目前没有公开资料显示 LTN-B19 主板上有标注的 UART / JTAG / SWD / SPI 测试点、焊盘或固件提取点。
- 可查到的相关线索仅限同代芯片与旧代：
  - STM32L4R9 本身支持 SWD/JTAG；Hi1132 内含 Cortex-M7。
  - XDA 有 Huawei Watch GT（GT1）固件 dump / mod / flashing 讨论，未形成公开可用工具链；帖中有人用 STM32L4R9 discovery kit 做开发。[XDA - Huawei Watch GT firmware dump, mods and flashing](https://xdaforums.com/t/huawei-watch-gt-firmware-dump-mods-and-flashing.4350685)（社区）
  - 没有 GT2 的公开固件 dump、测试点图或刷机流程记录（截至调研日）。
- **推测**：调试需要在拆机后从 STM32L4R9 的 SWD 引脚或未上件的测试焊盘找入口；是否启用读保护未知。**拆机前无软件 ADB/fastboot 入口，GT2 运行 LiteOS 而非 Android/WearOS，不要套用 WearOS 方法。**

### 3.6 认证与内部照片（FCC / NCC / Giteki / 3C）

- **FCC**：在 fccid.io 按 `LTN-B19` 检索只返回日本 Giteki 记录，未找到 LTN-B19 的 FCC ID（未见到 FCC internal photos）[fccid.io search LTN-B19](https://fccid.io/search.php?q=LTN-B19)（数据库检索）。归档的华为英文规格称 `LTN-B19` 符合 Directive 2014/53/EU（CE），证书可在 consumer.huawei.com/certification 查看[HUAWEI WATCH GT 2 Quick Start Guide (PDF)](https://cdn.woopic.com/c10f167280f2414abb346a5347e1ecd9/prod/binaries/files/838221_21493271_1_huawei_watch_gt_2_guide_rapide.pdf)（官方）。
- **NCC（台湾）**：`CCAK19LP1950T0`，设备名 “華為手錶 GT 2 / HUAWEI WATCH GT 2”，型号 LTN-B19，申请人 訊崴技術有限公司，核准 2019-09-25；文档列表有 External Photos、证书、BT LE 测试报告/测试布置照片（Legacy，未直接提供内部照片）[fccid.io - NCC CCAK19LP1950T0](https://fccid.io/NCC/CCAK19LP1950T0)（认证数据库）。
- **Giteki（日本）**：`018-190281`，型号 LTN-B19，Huawei Technologies Japan，认证 2019-09-06；频率 2402–2480MHz，功率记录 0.01W、2000kHz 间隔 40 通道[LTN-B19 — Giteki 018-190281](https://fccid.io/giteki/018-190281)（认证数据库）。
- **中国 3C**：2019-08 有报道称 LTN-B19 通过 3C 认证，含 “音频存储/播放”、支持 5W 充电[Huawei Central](https://www.huaweicentral.com/a-new-huawei-smartwatch-certified-in-china-could-it-be-watch-3-or-gt-2/)（社区转述）。
- **重要**：没有找到公开的 LTN-B19 内部照片（FCC internal photos 类）；eWiseTech/ifixit/vrm24 的拆解图是当前主要 PCB 外观来源。

### 3.7 已公开的芯片丝印/型号汇总

| 器件 | 型号/丝印 | 证据来源 | 是否直接来自 LTN-B19 |
|---|---|---|---|
| 蓝牙/音频 SoC | HiSilicon **Hi1132**（麒麟 A1，Hi1132GFCV110） | TechInsights DAN-B19 摘要、GT2 Pro 拆解、eWiseTech 46mm 写 “麒麟A1” | 46mm 写麒麟A1；具体丝印 Hi1132GFCV110 来自 DAN-B19/GT2 Pro（同代，待确认） |
| MCU | STMicroelectronics **STM32L4R9**（DAN-B19：L4R9ZI） | TechInsights DAN-B19、GT2 Pro 拆解 | 42mm 直接；46mm 未直接列出（推测同架构） |
| GNSS | Sony **CXD5605** / GT2 Pro **S4LP173** | TechInsights CXD5605 报告（取自 Watch GT 2）、GT2 Pro 拆解 | 46mm 未直接确认 |
| 闪存 | Toshiba **THGBMNG5D1LBAIK** 4GB（GT2 Pro） | GT2 Pro 拆解 | 否（Pro） |
| RAM | 2× AP Memory（GT2 Pro） | GT2 Pro 拆解 | 否（Pro） |
| Flash/NOR | MXIC（GT2 Pro） | GT2 Pro 拆解 | 否（Pro） |
| 音频 ADC | X-Powers **AC107**（GT2 Pro） | GT2 Pro 拆解 | 否（Pro） |
| 电子罗盘 | AKM **AK09918**（GT1 / GT2 Pro） | GT1 拆解、GT2 Pro 拆解 | 否（GT1/Pro），GT2 未确认 |
| IMU | ST 陀螺仪+加速度计（GT2 Pro，型号未列）；GT1 为 ST **LSM6DSL** | GT2 Pro / GT1 拆解 | 否 |
| NFC | ST **ST54H**（GT2 Pro）；GT1 为 NXP **PN80T** | GT2 Pro / GT1 拆解 | 否（Pro/GT1），GT2 中国版未确认 |
| 电池 | **HB472023ECW**（vrm24 拆 46mm 记录），3.82V 455mAh（商家） | vrm24 拆解、电池商家 | 是（拆解记录），容量有商家冲突 |

---

## 4. 代际差异与可迁移结论

| 型号 | 尺寸/屏幕 | 芯片/内存/电池 | 扬声器+麦克风 | NFC | 充电 | 与本机关系 |
|---|---|---|---|---|---|---|
| **LTN-B19**（本机） | 46mm / 1.39" 454×454 | 麒麟A1（Hi1132）+ STM32L4R9；32MB+4GB；455mAh | 有 | 仅中国版 | 2 针磁吸，无无线充电 | 目标机 |
| **DAN-B19** | 42mm / 1.2" 390×390 | 麒麟A1 + STM32L4R9ZI（TechInsights）；**16MB**+4GB；215mAh（华为官方） | 无 | 中国版也没有（官方表 42mm ×） | 2 针磁吸，无无线充电 | 同代小尺寸，主板/电池/屏幕/内存不同，SoC 结论可迁移，外围不可 |
| **HCT-B19**（GT 2e） | 46mm 同代 | 麒麟A1 同代；具体料号未在本轮核实 | 未核实（应与 46mm 不同） | 未核实 | 磁吸底座可与 GT2 通用（商家配件兼容列表） | 同代 46mm 衍生，仅部分结论可迁移，需单独核实 |
| **VID-B19**（GT 2 Pro） | 46mm / 1.39" 454×454 | 麒麟A1 Hi1132 + STM32L4R9；32MB+4GB；ATL 455mAh | 有 | ST54H NFC（拆解） | **支持无线充电** + 陶瓷后盖 | 同代高配，拆解 IC 清单完整，可作为 GT2 PCB 器件候选参考 |

数据来源：
- 46mm/42mm 官方规格对比：[华为官网 zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841)（官方）
- 42mm 型号/尺寸/重量：[iFixit 42mm 设备页](https://www.ifixit.com/Device/Huawei_Watch_GT_2_%2842_mm%29)（实测/维修）；[Notebookcheck](https://www.notebookcheck.net/Huawei-Watch-GT-2-Smartwatch-Review-Stupendously-smart-but-buggy.439541.0.html)（社区转述，42mm 16MB/215mAh）
- DAN-B19 芯片：[TechInsights DDT-2001-803](https://www.techinsights.com/products/ddt-2001-803)（实测摘要）
- GT 2e 型号 HCT-B19：[京东配件商品页](https://item.jd.com/10100039658075.html) 替换文案中出现 “DAN-B19/HCT-B19”（商家，社区转述，弱证据）；[华为防水检测机型清单](https://consumer.huawei.com/cn/support/content/zh-cn16012317/) 列有 WATCH GT 2e 运动款/活力款（官方，未给型号）
- GT2 Pro 拆解/无线充电：[OFweek GT2 Pro 拆解](https://wearable.ofweek.com/2021-03/ART-8330-5003-30489412.html)（实测）；[Android Authority GT2 Pro](https://androidauthority.com/huawei-watch-gt-2-pro-review-1157184)（社区转述，455mAh 无线充电）
- 所有 46mm GT2 均为 LTN-B19：4PDA 讨论帖 “GT2 46mm абсолютно все LTN-B19”（社区转述）[4PDA 讨论 st=19320](https://4pda.to/forum/index.php?showtopic=967235&st=19320)

**可迁移性结论**：
- **可放心迁移**：型号-尺寸映射（LTN-B19=46mm）、官方规格（屏幕/电池/内存/传感器类别/5ATM/充电/蓝牙/NFC 地区差异）、拆解机械步骤（46mm 与 42mm 均为 4 颗 T2 开背盖 + 后盖连接排线，但内部件不同）。
- **有条件迁移**：Hi1132 + STM32L4R9 双芯架构（42mm TechInsights + Pro 拆解 + 46mm eWiseTech 写麒麟A1 支持）；GNSS 为 Sony 方案（TechInsights 称取自 Watch GT 2，具体 46mm 未拍照确认）；传感器/NFC/音频器件型号（Pro 清单纯属同代参考，不能替代 LTN-B19 实机丝印）。
- **不可迁移**：电池型号/容量（42mm 215mAh vs 46mm 455mAh）、RAM（16MB vs 32MB）、屏幕尺寸/分辨率、是否有麦克风/扬声器、无线充电（仅 Pro）、外形尺寸/表带宽度。

---

## 5. 关键事实交叉核验与冲突

| 事实 | 来源 A | 来源 B | 结论 |
|---|---|---|---|
| LTN-B19 = 46mm / DAN-B19 = 42mm | 华为官网支持列表（官方）[zh-cn16089168](https://consumer.huawei.com/cn/support/content/zh-cn16089168/) | iFixit 46mm 页写 “model LTN-B19”[iFixit](https://www.ifixit.com/Device/Huawei_Watch_GT_2_%2846_mm%29)、GSMArena 规格页 “Models LTN-B19, DAN-B19”[GSMArena](https://www.gsmarena.com/huawei_watch_gt_2-9888.php) | 一致，确认 |
| 32MB RAM + 4GB ROM（46mm） | 华为官网中文对比（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) | GSMArena 评测（42mm 对比 16MB）、iFixit 46mm 页 | 一致，确认 |
| 455mAh（46mm） | 华为官网中文对比（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) | iFixit、Notebookcheck、GSMArena、TechAdvisor | 一致，确认 |
| 电池料号 HB472023ECW = 455mAh | vrm24 拆 46mm 记录丝印 `HB472023ECW`[vrm24](https://vrm24.com/instructions/how-to-disassemble-huawei-watch-gt2) + 商家标 455mAh | 另一商家把 `HB472023ECW` 标 215mAh（42mm），且常与 `HB532729ECW` 并列 | **冲突**：丝印来自拆解较可靠，容量需实机核对；不据此买电池 |
| GNSS 星座：GPS+GLONASS+Galileo | 官方 FAQ 只写 GPS+GLONASS[FAQ](https://consumer.huawei.com/ph/support/content/en-us00766303/)；官方中文写 GPS+北斗 | GSMArena / Android Authority / 4PDA 写 GPS+GLONASS+GALILEO[GSMArena](https://www.gsmarena.com/huawei_watch_gt_2-9888.php)、[4PDA](https://4pda.to/2019/10/04/362434/) | **官方与评测不一致**；Sony 多模 GNSS 芯片支持多星座，但具体固件是否启用 Galileo 待实机验证 |
| NFC 仅中国版 46mm | 官方中文对比页（46mm 门禁卡/公交 √，42mm ×）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) | GSMArena “NFC Yes (China only)”、Android Authority 向华为确认海外无 NFC | 一致，确认 |
| 无 Wi-Fi / 无蜂窝 | 官方规格无 Wi-Fi/蜂窝[specs](https://consumer.huawei.com/ca/wearables/watch-gt2/specs/) | GSMArena / Android Authority / PhoneArena / 4PDA 均无 Wi-Fi/LTE；**XDA 文章规格表误写 Wi-Fi** 且称存储 2GB | 冲突中 XDA 为个别错误；以官方+多家评测为准：无 Wi-Fi、无蜂窝，4GB 存储 |
| 蓝牙版本 5.1 | 华为官网写 BT 5.1（官方）[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) | GSMArena 规格页 5.1、评测页写 5.0（编辑不一致）；GSMArena 新闻/Notebookcheck 写 5.1 | 以官方 5.1 为准；评测页 “5.0” 属笔误 |
| 42mm RAM 16MB | 华为官网中文对比（官方）写 16MB[zh-cn00758841](https://consumer.huawei.com/cn/support/content/zh-cn00758841) | iFixit 42mm 页写 “4GB 32MB RAM”（与 46mm 相同） | **冲突**：官方+Notebookcheck 支持 16MB，iFixit 42mm 页疑复制错误 |
| “GT2-70C” 型号后缀 | 华为 FAQ：蓝牙名 `HUAWEI WATCH GT 2-xxx`、xxx 不同[FAQ](https://consumer.huawei.com/ph/support/content/en-us00766303/) | codoon 实测文写 xxx 为 MAC 后 3 位；德文论坛用户设备名 `gt2-02a`/型号 DAN-B19 | **未找到 “GT2-70C” 官方记录**；支持 “后缀是设备名而非型号” 的解释，待实机确认 |
| 充电 5V/≤2h/无无线充电 | 官方规格 5V 0.5/1/1.5/2A、≤2h[官方](https://consumer.huawei.com/cn/support/content/zh-cn00758841) | GSMArena/Android Authority/PhoneArena 实测无 Qi、磁吸 2 针 | 一致（部分零售页写 5V/1A 属最低要求） |

---

## 搜索记录

**使用过的关键词（中/英/俄）：**
- `HUAWEI WATCH GT2-70C LTN-B19`、`"GT2-70C"`、`"WATCH GT2-70C"`、`"GT2-70C" 华为 手表`、`"GT2-70C" 曜石黑/运动款/时尚款`
- `Huawei Watch GT 2 46mm LBN-B19 specifications Kirin A1 teardown FCC`
- `FCC ID LTN-B19 Huawei Watch GT 2 internal photos`、`fccid.io LTN-B19`、`LTN-B19 CMIIT`、`Huawei Watch GT 2 certified China 3C`
- `Huawei Watch GT 2 Hi1132 STM32L4R9 schematic test points JTAG SWD SPI firmware hacking`
- `HiSilicon Hi1132 Kirin A1 Cortex-M7 356 MHz datasheet`
- `Huawei Watch GT 2 46mm teardown components sensor list`
- `Huawei Watch GT 2 NFC China only ST54H 46mm teardown`
- `Huawei Watch GT 2 wireless charging coil no wireless charging pogo pin`
- `Huawei Watch GT 2 eSIM LTE cellular version does not exist`
- `Huawei Watch GT 2 46mm 42mm DAN-B19 LTN-B19 区别 参数 对比 芯片 内存`
- `华为 WATCH GT2 拆解 主板 IC Hi1132 STM32L4R9 传感器 型号`
- `Huawei Watch GT2 70C 42mm 46mm 型号 对应`、`HUAWEI WATCH GT2-70C huawei health`
- `Huawei Watch GT 2 device name "gt2-" suffix Bluetooth name last digits`
- `4pda Huawei Watch GT 2 LTN-B19 разборка прошивка Kirin A1`、`4pda HUAWEI Watch GT 2 прошивки 1039071`、`4pda разборка плата чип Hi1132 STM32`
- `"HB472023ECW" Huawei Watch GT 2 battery 455mAh`
- `Huawei Watch GT 2 Pro GT2e GT2 42mm hardware differences teardown`
- `Huawei Watch GT 2 firmware version list LTN-B19 1.0.10.8`

**网站/来源（实际查看或检索命中）：**
- 华为官网：consumer.huawei.com（中文支持页 zh-cn00758841、zh-cn16089168、my/support、sg/support、ph/support FAQ、ca/specs、en/support/wearables/watch-gt2、en-gb00736852、Wayback 存档英文 specs）；consumer-tkbdownload、华为官方 PDF 镜像（mydigi 中文指南、Amazon 英文 User Guide、woopic 快速指南、fotosklad 俄文快速指南）
- iFixit（46mm/42mm 设备页、主板更换、电池问答、开盖/屏幕指南）
- vrm24（LTN-B19/DAN-B19 拆解、LTN-B19V 换屏）
- TechInsights（DDT-2001-803、BFR-2001-806、BFR-1911-801）
- 电子发烧友 5g.elecfans.com、OFweek、EEWorld、逆天PCB 论坛（eWiseTech 拆解转载）
- GSMArena、Notebookcheck、Android Authority、TechAdvisor、PhoneArena、Wareable、TeChaeris、geardiary、XDA、Huawei Central、winfuture、HuaweiBlog.de、schmidtisblog.de、faceoff.watch、watch-wiki.net、device.report
- 4PDA（评测页、讨论帖 showtopic=967235、固件帖 showtopic=1039071）、mobile-review.com、gadget-style.ru、vrm24 俄文
- fccid.io（NCC CCAK19LP1950T0、Giteki 018-190281、QIS grantees 列表）
- 中文媒体/社区：IT之家、砍柴网、什么值得买、cnmo、百度百科、苏宁/京东商品页（参数与配件兼容信息）
- GitHub API：搜索仓库/代码 `LTN-B19`、`GT2-70C`（代码搜索需认证，仓库搜索只命中本仓库 Project.GT2）

---

## 未解问题与验证方法

1. **“GT2-70C” 后缀的确切来源与含义**
   - 未知：是蓝牙设备名 MAC 后缀、包装 SKU 后缀，还是某个区域版本号；公开资料无 “GT2-70C” 记录。
   - 验证：实机 `设置 > 关于` 看 “设备名称/型号/MAC”；对照背面激光刻字的 `HUAWEI WATCH GT 2-XXX` 与 MAC 后 3 位；拍包装盒条码区型号/颜色/SN。若设备名后缀与 MAC 后三位一致，则假说坐实。
2. **LTN-B19 主板完整 IC 清单与丝印**
   - 未知：46mm 是否与 42mm/Pro 一样是 Hi1132GFCV110 + STM32L4R9ZI；RAM/Flash/GNSS/NFC/音频/IMU/罗盘具体料号；是否有中国版专用的 NFC 芯片。
   - 验证：拆机后高分辨率微距拍主板正反面（拆屏蔽罩/胶带）；读丝印并与 TechInsights/GT2 Pro 清单交叉比对；用 `strings`/固件侧信息（若后续能 dump）辅助确认。
3. **调试接口（UART/JTAG/SWD/SPI）与固件提取入口**
   - 未知：有无未上件测试焊盘、是否暴露 SWD、STM32L4R9 是否锁读保护、Hi1132 能否单独调试/刷写。
   - 验证：拆机目视找 TP/未上件焊盘与 4/6/10 pin 排针位；万用表通断追踪到 STM32L4R9 SWD 引脚；示波器/逻辑分析仪看启动时 UART 是否有日志；全程先拍照记录，不从猜测引脚加电。
4. **GNSS 实际支持的星座（Galileo/北斗）随地区与固件差异**
   - 未知：官方中文只写 GPS+北斗、全球写 GPS+GLONASS，评测写 GPS+GLONASS+Galileo。
   - 验证：户外空旷处开始 GPS 运动，记录首次定位时间与轨迹；用 Android 蓝牙抓包/厂商日志（若可得）或对比已知位置；查看 `设置 > 关于` 固件版本与区域。
5. **电池料号/容量冲突（HB472023ECW vs HB532729ECW）**
   - 未知：46mm 实际电池丝印与额定容量（455mAh vs 部分商家标 215mAh）。
   - 验证：拆后盖直接读电池丝印、容量与电压；不要仅凭商家标题购买。
6. **42mm iFixit RAM 32MB 与官方 16MB 的冲突**（本机是 46mm，影响外设资料可信度判断）
   - 验证：若手头有 42mm 工程机/资料，看固件内存映射或 teardown；本机不强求。

---

## 机主可做的实机确认清单

> 通用前提：记录当前固件版本与区域；不要在未备份/未记录前刷机、恢复出厂或短接任何焊盘。涉及拆机的操作均有不可逆风险（见各条）。

### A. 不开机即可确认（零风险 / 低风险）

| 目的 | 操作 | 风险 |
|---|---|---|
| 确认 “LTN-B19 = 46mm” | 看表背激光刻字：`MODEL: LTN-B19`，蓝牙名格式 `HUAWEI WATCH GT 2-XXX`；用卡尺量直径约 45.9mm、厚约 10.7mm；称重约 41g（不含表带） | 无 |
| 验证 “70C” 是否 MAC 后缀 | 记下背面 `MAC:` 12 位字符与其后 3 位；对照蓝牙名/设置里的设备名称后缀是否 `70C`；拍背面标签照片（公开仓库提交前遮挡 SN/MAC） | 无；注意隐私，勿公开 SN/MAC |
| 确认传感器/麦克风/扬声器开孔 | 观察后盖光学心率窗、充电 2 针触点；表壳侧面/顶部扬声器与麦克风开孔；42mm 无此开孔 | 无 |
| 确认充电器 | 拍充电底座：2 针磁吸触点、USB-C 口；确认是否原装（无无线充电线圈特征） | 无 |
| 确认包装/配件版本 | 拍包装盒型号、颜色、表带类型、SN 位置；对照 46mm 的运动款/时尚款/尊享款/新年款 | 无 |

### B. 开机可查（低风险；避免升级/重置）

| 目的 | 操作 | 风险 |
|---|---|---|
| 读取型号/系统/版本 | `设置 > 关于`（或 `设置 > 关于手表`）：记录设备名称、型号、序列号（勿外泄）、MAC（勿外泄）、软件版本 | 无；注意不要公开 SN/MAC |
| 确认蓝牙名后缀 | 手机蓝牙扫描或华为运动健康设备信息页看名称是否为 `HUAWEI WATCH GT 2-70C`；与背面 MAC 末 3 位比对 | 无 |
| 确认 NFC 版本 | 查看应用列表/设置是否有 “门禁卡/NFC公交卡/华为钱包”；只有中国版 46mm 才有；记录地区/系统语言 | 无 |
| 确认蓝牙通话/外放（46mm 特征） | 配对华为运动健康后拨一通电话、放一首本地音乐，确认扬声器/麦克风工作 | 无；通话内容注意隐私 |
| 确认 GNSS 与传感器 | 户外空旷处启动跑步/GPS 记录，观察定位时间、轨迹、海拔/气压/心率/指南针显示 | 无；耗电 |
| 记录版本，不点 OTA | 记录当前版本后再决定是否升级；新固件可能改变功能/界面（如 2022 年更新曾出现触控问题反馈） | 中：升级通常不可回退，可能影响已知行为；先记录版本 |
| 查看是否支持 SpO2/早搏筛查 | 功能菜单确认；这些依赖固件版本和华为手机 | 无 |

（参考：`设置 > 关于` 含设备名称、型号、软件版本、SN、MAC 的官方路径见[华为官网 - 华为手表查看设备信息](https://consumer.huawei.com/cn/support/content/zh-cn15803244)（官方）；设备名为蓝牙名、背面刻字见[华为 FAQ](https://consumer.huawei.com/ph/support/content/en-us00766303/)（官方）。）

### C. 拆机后确认（中高风险：破坏防水、可能损坏外壳/排线/屏幕，电池焊死难恢复）

**拆前准备与风险控制：**
- 拆机将导致 **5ATM 防水失效**，恢复需重新打胶/更换防水胶圈；不在保修或接受失去防水前不要拆。
- 准备好塑料撬片、镊子、Torx T2、Phillips #00/#000、加热台/热风、防静电工具、绝缘胶带、微距相机；全程拍照记录螺丝与排线位置。
- **先断开电池排线/连接器再操作主板**；不要用金属工具短接电池或焊盘；不确定的焊盘不要加电探测。
- 若目的只是记录丝印，优先只开后盖，不动屏幕；屏幕由胶固定，分离风险最高。
- 拆后回退：按相反顺序装回，检查所有 BTB 到位、螺丝规格正确、防水胶圈完整；若无法保证防水，按 “不再防水” 使用。

| 目的 | 操作 | 风险/备注 |
|---|---|---|
| 核对电池型号与容量 | 打开后盖后拍电池丝印（`HB472023ECW`?）、电压/容量/认证标记；对照 §3.3 冲突 | 后盖有电池排线，开后盖不要拉断；电池底胶很粘 |
| 读取主板芯片丝印 | 拆下子板/主板前先拍照；逐步拆下 4×T2、2×Phillips #00、3×Phillips #00；拍主板正反面高清微距（Hi1132、STM32L4R9、RAM、Flash、PMIC、GNSS、NFC、音频、IMU、罗盘） | 中：BTB 易损、屏蔽罩卡扣需小心；屏幕排线支架有倒钩（iFixit 提示难拆） |
| 找调试/测试点 | 在主板正反面找未上件焊盘、`TP`/`TEST` 丝印、4/6 pin 焊盘；记录位置，先不通电；必要时万用表通断追踪至 STM32L4R9 的 SWD 引脚 | 高：误触/短接可能损坏芯片；需要电路知识；无公开参考图，务必先拍照存档 |
| 确认 NFC 是否存在及芯片 | 中国版 46mm 看后盖/屏幕排线是否有 NFC 线圈及主板 NFC 芯片（参考 GT2 Pro 的 ST54H）；外版检查是否空焊 | 中：拆屏幕排线风险高 |
| 确认 GNSS 芯片 | 拍 GNSS 屏蔽区芯片丝印，与 Sony CXD5605/S4LP173 对照 | 低-中：拆屏蔽罩可能划伤 |
| 确认存储芯片 | 读 RAM/Flash 丝印（对照 GT2 Pro 的 AP Memory / MXIC / Toshiba） | 低：仅拍照即可 |
| 记录屏蔽罩/排线/天线布局 | 拍天线弹片、扬声器/麦克风排线、按键板 FPC、电池与心率板焊点 | 低：仅为记录，注意别扯排线 |

---

*本笔记为第 0 步公开资料调研，所有“未验证/推测”项均需机主实机或后续拆机照片确认。*
