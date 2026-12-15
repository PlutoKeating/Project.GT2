# scripts

可复用脚本与工具。每个脚本在文件头写明用途、只读边界、退出码、局限与风险；只使用 Python 3 标准库，不联网、不修改输入、不刷写。

| 脚本 | 用途 | 验证 |
|---|---|---|
| `hwt_inspect.py` | 只读检查 `.hwt` / 裸 `com.huawei.watchface`：ZIP 条目、`description.xml`、头/FAT/标记、图片像素流 | `tests/test_hwt_inspect.py`（38 项） |
| `fw_probe.py` | 只读解析候选固件 `.bin.apk` 头部/组件表、哈希、熵与 `filelist.xml` 校验 | `tests/test_fw_probe.py`（21 项） |

运行测试：`python3 -m unittest discover -s tests -v`。使用说明见 `docs/04-tools/README.md`。
