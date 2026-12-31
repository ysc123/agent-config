# Codex 与 Antigravity 公共配置

在本仓库维护规则和四个公共 Skill。两端使用各自的本地实体文件，编辑源文件后按需分发。日常加载无需读取配置仓库或挂载外置盘。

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

只编辑 `skills/` 下的公共源。无参数时仅处理全部四个 Skill，指定名称时只处理一个。目标为 `~/.codex/skills`、`~/.gemini/config/skills` 中的对应文件。

| 入口 | 维护范围 |
| --- | --- |
| wiki-read | 读取项目索引和分支日报，命名交给各端全局规则 |
| wiki-daily | 当前窗口日报归档 |
| wiki-ingest | 入库流程及 scripts/verify_ingest.py |
| retro | 按需复盘当前窗口 |

```sh
python3 scripts/sync.py
python3 scripts/sync.py wiki-daily
python3 scripts/sync.py wiki-daily --apply
```

知识库仍在 `/Volumes/ysc-External/workspace/frontend-wiki`，具体归档规约以知识库为准。分发配置不会执行入库脚本、创建提交或推送。

## 冲突处理

- 在本机使用 Python 3.9 或以上。无 `--apply` 时不写入。脚本只处理明确列出的文件，不删除其他文件。
- `.sync-state.json` 保存上次分发的内容摘要。两端全局文件各有单独的记录，公共 Skill 沿用每个相对路径一条记录。首次统一前的两份全局文件保存在 `.backups/before-rules/`。摘要和备份均不纳入 Git。
- 目标同时不同于上次分发内容和当前生成结果时，整批在写入前停止。先审阅差异，将需要保留的变更合并到公共源或客户端专属文件。若仍有冲突，手动协调目标文件和生成内容后再分发。没有强制覆盖选项。
- 文件缺失或路径含软链接时停止。逐文件替换，不保证两端整体原子更新。中断时先确认已更新的路径，再用同一版源文件继续。勿删除同步摘要。
