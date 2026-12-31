# Codex 与 Antigravity 公共配置

在本仓库维护六类公共规则和五个公共 Skill。客户端继续使用本地实体文件，按需分发。同步配置无需挂载外置盘，不会启动客户端、运行知识库脚本、提交或推送 Git，也没有后台自动同步。

## 日常操作

在本仓库根目录使用 macOS 上的 Python 3.9 或以上版本，仅依赖标准库。命令默认只读，执行写入时明确加 `--apply`。

| 需求 | 命令 |
| --- | --- |
| 查看两个客户端全部受管文件的状态 | `python3 scripts/sync.py status` |
| 查看全局规则的逐行差异 | `python3 scripts/sync.py diff rules` |
| 预览全部改动 | `python3 scripts/sync.py sync` |
| 只分发全局规则 | `python3 scripts/sync.py sync rules --apply` |
| 只分发一个 Skill | `python3 scripts/sync.py sync wiki-daily --apply` |
| 分发全部规则与公共 Skill | `python3 scripts/sync.py sync all --apply` |
| 查看本机分发批次 | `python3 scripts/sync.py history` |
| 预览撤销最近一次未回滚的分发 | `python3 scripts/sync.py rollback` |
| 预览恢复中断的操作 | `python3 scripts/sync.py recover` |

`status`、`diff`、`sync` 和 `init` 支持 `all`、`rules`、`skills` 或单个 Skill 名称，默认范围为 `all`。保留旧用法，直接运行 `python3 scripts/sync.py` 仍只预览公共 Skill，`rules` 或单个 Skill 名称也可直接跟在脚本名后。只读查询不创建状态、锁文件或备份。

## 新电脑和新增入口

新电脑先克隆仓库，建议位置为 `~/workspace/agent-config`。不要从旧电脑复制同步记录或备份。先预览，再按所需范围部署。

```sh
python3 scripts/sync.py init
python3 scripts/sync.py init all --apply
```

- `init` 创建缺失文件、登记内容相同的现有文件。遇到已有不同内容时整批停止，避免覆盖用户原有规则。可先用 `init skills` 单独处理公共 Skill，再人工合并全局规则。切勿把本机凭据写进公共源。
- 已使用旧工具的电脑不必重新初始化。脚本读取旧记录后按客户端分别管理摘要。首次分发新入口可用 `python3 scripts/sync.py sync agent-config --apply`。已登记但被删除的文件需要明确使用 `init` 补装。
- 完成分发且客户端发现该 Skill 后，可用自然语言请求“检查两端配置”“查看分发历史”或“预览回滚”。支持显式选择 Skill 的客户端也可选择 `agent-config` 后附加 `status`、`diff`、`sync`、`history` 等参数。调用 Skill 依赖本机配置仓库和脚本。

## 修改全局规则

| 维护位置 | 内容 |
| --- | --- |
| `rules/verification.md` | 改动范围、验证授权、交付边界 |
| `rules/wiki.md` | 共享知识库与当前窗口日报入口 |
| `rules/git.md` | 首次修改和合并、发布前的远端同步 |
| `rules/gitlab.md` | GitLab MCP 只读查阅 |
| `rules/engineering.md` | 工程判断、根因排查和最小改动 |
| `rules/retro.md` | 按需复盘范围和写入限制 |
| `agents/codex/title.md` | Codex 桌面端会话命名 |
| `agents/antigravity/title.md` | Antigravity 会话命名 |
| `agents/antigravity/scope.md` | 简体中文、工作树定位、局部修复和 Git 查询约定 |

在仓库根目录运行以下命令。第一条只显示差异，第二条在授权分发时执行。

```sh
python3 scripts/sync.py rules
python3 scripts/sync.py rules --apply
```

`rules` 只生成 `~/.codex/AGENTS.md` 和 `~/.gemini/GEMINI.md`。请将公共改动写进对应的公共文件，客户端差异写进相应的专属文件。同步脚本按固定顺序拼接完整内容。新增文件需要明确加入脚本清单。Antigravity 前端约定 `~/.gemini/config/GEMINI.md`、两端模型、密钥和权限配置独立维护。

## 修改公共 Skill

只编辑 `skills/` 下的公共源。无参数时仅处理全部五个 Skill，指定名称时只处理一个。目标为 `~/.codex/skills`、`~/.gemini/config/skills` 中的对应文件。

| 入口 | 维护范围 |
| --- | --- |
| wiki-read | 读取项目索引和分支日报，命名交给各端全局规则 |
| wiki-daily | 当前窗口日报归档 |
| wiki-ingest | 入库流程及 scripts/verify_ingest.py |
| retro | 按需复盘当前窗口 |
| agent-config | 管理双端配置、差异、分发与恢复 |

```sh
python3 scripts/sync.py
python3 scripts/sync.py wiki-daily
python3 scripts/sync.py wiki-daily --apply
```

知识库仍在 `/Volumes/ysc-External/workspace/frontend-wiki`，具体归档规约以知识库为准。分发配置不会执行入库脚本、创建提交或推送。

## 备份、回滚和中断恢复

每个有写入的批次先在 `.backups/<UTC批次ID>/` 保存将被替换的文件及同步记录原文。清单 `manifest.json` 记录操作、范围、完成状态和各文件写入前后的摘要、权限。新增文件没有旧副本。历史仅限本机，`.sync-state.json` 与 `.backups/` 已由 Git 忽略。首次统一前的 `.backups/before-rules/` 是旧版手工备份，不列入可回滚批次。

1. 运行 `python3 scripts/sync.py history`。选择已完成的分发批次，或直接预览 `python3 scripts/sync.py rollback`。默认跳过已撤销、仅登记基准及恢复操作。
2. 用 `python3 scripts/sync.py rollback <批次ID>` 查看将恢复和移除的文件。将占位符替换为实际 ID。决定执行后，用同一条命令加 `--apply`。回滚本身也会先备份。
3. 只撤销选中批次涉及的客户端改动。批次新建的文件仅在仍与分发结果一致时移除，保留目录和其他文件。若之后有其他改动或权限变化，整批回滚停止。多个批次修改了同一文件时，从最近的批次依次回退。
4. 回滚不会改动仓库源文件和 Git 历史。下次分发前先决定是否也需要调整公共源，避免再次分发已撤销的版本。

同步遇到客户端独立修改时会报告冲突并停止。把应保留的改动合并到公共源或专属文件，再人工协调冲突副本。没有强制覆盖选项。目标文件或父目录含软链接时拒绝处理。差异可能包含本机私有文本，分享前先脱敏。

每个文件单独替换。写入失败会尝试自动恢复。突然断电或进程被终止可能留下 `pending` 批次。先运行 `python3 scripts/sync.py recover`，再用 `python3 scripts/sync.py recover --apply` 恢复。工具仅处理可确认属于本批写入的内容，遇到独立修改会保留现场并指出冲突文件。全部恢复后批次标为 `recovered`。存在未完成批次时仍可查状态、差异和历史，不能开始其他写入。
