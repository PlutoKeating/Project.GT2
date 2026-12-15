> 全局规范由 UltraCode 加载。若当前工具没有加载，先读 `.agents/AGENTS.md`，再读本文件。

# AGENTS.md — Project.GT2

## 这个仓库是什么

华为 Watch GT2-70C（型号 LTN-B19）的破解与二次开发手册及资源库：整理硬件资源、社区破解方案、工具脚本与实战记录，供本机主人在自有设备上做逆向研究与二次开发，并作为公开资料给同类玩机者参考。

## 命令

- 安装：目前无构建依赖；脚本按各自文件头说明安装依赖（Python 3 / Bash / adb / hdc 等）。
- 验证：`git status --short`；脚本改动按「最小验证」执行。
- 本地运行：见各 `scripts/` 文件的 `--help` 或头部注释。

## 目录

| 目录 | 装什么 | 生命周期 |
|---|---|---|
| `.agents/` | UltraCode 项目规范副本（内核与 playbook），由 `project-constitution` 维护 | 长期，不手改 |
| `docs/` | Handbook 正文：硬件资源、破解方案、操作指南、社区引用 | 长期 |
| `notes/` | 调研笔记、原始线索、待验证假设 | 持续更新，定期归档进 `docs/` 或 `reports/` |
| `data/` | 结构化资料：规格表、版本/校验和、资源索引、脱敏样本 | 长期，只放脱敏数据 |
| `reports/` | 阶段性调研报告与验证结论 | 长期 |
| `scripts/` | 可复用的脚本与工具 | 长期 |
| `tests/` | 脚本的 unittest 测试（标准库） | 长期 |

## 文档地图

- Handbook 入口：`docs/README.md`
- 硬件章节与拆机指南：`docs/01-hardware/`
- 实机确认记录：`data/device-verification.md`
- 决策记录：`docs/decisions/`（需要时新建）
- 调研报告：`reports/`
- 长任务状态：`.ralph/PROGRESS.md`、`.ralph/HANDOFF.md`

## 长任务状态

- 进度与交接文件位置：`.ralph/PROGRESS.md`、`.ralph/HANDOFF.md`（可提交）

## 最小验证

- 改文档：通读一遍，检查目录与链接存在。
- 改脚本：`bash -n <script>` 或 `python3 -m py_compile <script>`，再跑一次入口 `--help` 或最小示例。
- 改测试/脚本逻辑：`python3 -m unittest discover -s tests -v`。
- 合并前全量：上述全部执行一遍，并确认 `git status --short` 只剩预期改动。

## 本地硬约束

- 公开仓库，提交前必须脱敏：不提交设备序列号 / SN / IMEI / MAC / 蓝牙地址、华为账号、token、密钥、Cookie、私有 IP、含个人路径的未清洗日志等。原始未脱敏资料只放本机 `local/`（已 gitignore）。
- 不提交华为专有固件原文件；在文档或 `data/` 中记录来源链接、版本、SHA256 与获取方式。
- 硬件操作（拆壳、接线、短接、刷机）由机主本人执行；脚本必须写明风险与回退方式。
- 仅用于自有设备的逆向研究、互操作与教育用途。

## 谁能授权

- 生产发布：无生产环境。
- 改仓库可见性 / 推送 `main`：PlutoKeating。

## 分支与评审

- 默认分支：`main`
- 合并规则：单人维护；涉及脚本、数据或跨目录改动时，提交前做一次独立 review 或最小验证并记录结果。
