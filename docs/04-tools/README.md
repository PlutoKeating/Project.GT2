# 04 工具

本仓库脚本只读、离线、仅用 Python 3 标准库；不修改输入文件、不联网、不连接设备、不刷写。运行环境 Python 3（当前验证版本 3.14）。

测试命令：

```bash
python3 -m unittest discover -s tests -v
```

2026-12-15 验证：59 项 unittest 全部通过（`.hwt` 检查器 38 项 + 固件探针 21 项）。

## `scripts/hwt_inspect.py` — 表盘包只读检查器

检查 `.hwt`（ZIP）或裸 `com.huawei.watchface` 的容器结构、`description.xml` 字段、16 字节小端头、长度自洽、FAT 范围、8 字节标记、图片头与 BGRA/RGB565 像素流（32 位字 RLE）终止位置。

```bash
python3 scripts/hwt_inspect.py <file.hwt|com.huawei.watchface>
python3 scripts/hwt_inspect.py <file.hwt> --json
```

- 退出码：`0` 检查完成且无结构错误（警告不影响）；`1` 读取失败、ZIP 无效或发现结构不一致。
- 安全上限（防畸形/炸弹输入）：输入文件 ≤ 64 MiB、`description.xml` 解压后 ≤ 4 MiB、`com.huawei.watchface` 解压后 ≤ 64 MiB；超限报错并退出 1；条目文件名非法 UTF-8、截断、FAT 重叠等畸形输入均给出中文错误与合法 `--json`。
- 局限：尚无 LTN-B19 官方 `.hwt` 样本实测；不解析 protobuf 布局与资源引用；未知像素格式标记 `unverified`；不处理内嵌 ZIP（HWHD09）与加密主题容器。
- 详细格式核对、字段语义与待复核项：`reports/2026-12-15-hwt格式核对与检查器.md`（含官方 GT2 46mm `.hwt` 到手后的复核命令）。

## `scripts/fw_probe.py` — 候选固件 `.bin.apk` 只读探针

解析华为 Watch GT2 候选固件 `.bin.apk` 的头部/组件表，计算 MD5/SHA256、大小、载荷熵与容器特征，并可选核对随包 `filelist.xml` 的声明 MD5/大小。

```bash
python3 scripts/fw_probe.py <file.bin.apk> [--filelist <filelist.xml>] [--json]
```

- 退出码：`0` 仅表示结构解析成功，且提供 `--filelist` 时其声明 MD5/大小一致；不能证明来源可信或可刷机；`1` 输入不可读或结构校验失败。组件摘要比较标为 `unverified`（算法未确认），仅供参考，不代表完整性校验通过。
- 对公开候选包 `1.0.13.20` 的运行结果：`ok=true`、`filelist.verified=true`（MD5 与大小一致）；30 项组件表；载荷起点 `0x656`；全载荷熵 `6.036907`；末尾 256 字节非零块含义未确认。
- 防畸形输入：组件表最多 1024 项 / 49152 字节；表尾间隙只读取至多 64 字节预览（JSON 中 `gap.size` 为真实大小，`preview_size`/`truncated` 标明截断）；错误 `--json` 输出含 `ok=false`、`error`、`errors`、`tool`、`read_only`、`warning` 一致字段。
- 警示：候选包来源可信度低（仓库描述写 LTN-B29，组件名是 LTN-B19，无官方哈希对照），**不能据此刷机**。
- 详细取证结论：`reports/2026-12-15-固件候选包离线分析.md`；元数据索引：`data/firmware/versions.md`。

## 约定

- 脚本文件头写明用途、只读边界、退出码与局限。
- 测试使用标准库 `unittest` 与临时目录合成夹具，不依赖大文件样本，不写仓库目录。
- 不把固件本体、官方/第三方表盘包、个人设备标识写入仓库；原始文件仅放 `local/`（gitignore）。
