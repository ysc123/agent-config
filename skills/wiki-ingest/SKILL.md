---
name: wiki-ingest
description: >-
  盘点当前项目（或指定项目）在共享前端知识库中的所有 pending 日报，对照当前 master 主干源码核实终态后批量 ingest 至 wiki/，更新日报状态并在 frontend-wiki 本地自动 git commit（不 push）。仅在用户显式调用 /wiki-ingest、$wiki-ingest 或要求将项目日报入库到 wiki 时使用。
---

# 项目日报批量 Ingest（对照主干核实）

本 Skill 用于将 `raw/daily-logs/` 中待入库（`pending`）的日报提炼进 `wiki/`，规约以 `/Volumes/ysc-External/workspace/frontend-wiki/AGENTS.md` 为唯一维护源。

## 参数与模式

- **默认模式（`/wiki-ingest` 或 `$wiki-ingest`）**：自动识别当前工作区项目，盘点全部 `pending` 日报，对照目标主干源码（默认本地 `master`）核实并全部 ingest，校验通过后在 `frontend-wiki` **本地自动 `git commit`（不执行 `git push`）**。
- **指定项目（如 `/wiki-ingest b2c-global`）**：按指定项目标识执行。
- **仅盘点（含 `先盘点` / `盘点` / `--dry-run`）**：只输出待入库日报清单、分支与入库状态统计，不写任何文件、不 commit。
- **跳过提交（含 `不 commit` / `--no-commit`）**：完成入库与校验后保留工作区改动，不执行 `git commit`。

## 执行步骤

1. **实际读取知识库规约与索引**（只读）：
   - `/Volumes/ysc-External/workspace/frontend-wiki/AGENTS.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/AGENT_ENTRY.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/wiki/index.md`
2. **盘点待入库日报与项目现状**：
   - 定位规范项目标识与源码路径，扫描 `/Volumes/ysc-External/workspace/frontend-wiki/raw/daily-logs/` 找出该项目全部 `pending` 日报（含早期无 `Ingest Status` 或旧 `-pending.md` 文件；跨项目混合日报需说明并避开未授权范围）。
   - 若为「仅盘点」模式，汇总清单与建议范围后直接结束。
   - 通读全部目标 `pending` 日报与该项目既有 `wiki/projects/<project>/*.md`。
3. **对照主干源码核实终态（只读）**：
   - 只读查看业务仓当前主干（如 `master`）相关源码与近期提交（不执行 `git fetch`/`git pull`，不改业务源码），淘汰已被后续提交覆盖的临时方案/中间状态，识别尚无实证的不确定项。
4. **更新 `wiki/` 页面与清理同页过时项**：
   - 按 `AGENTS.md` `Page Routing` 优先更新既有项目页（`index` / `architecture` / `modules` / `routes` / `api-map` / `business-flows` / `known-issues`），业务规则与技术实现分离；仅在出现跨项目可复用方案时新增 `wiki/solutions/*.md`。
   - 顺手修正同页中已与当前主干不符的过时信息（如已恢复的临时开关、已定案的待确认项、已迁移的源码绝对路径）。
   - 同步更新 `wiki/index.md`、`wiki/overview.md`、`wiki/log.md`。
5. **加锁更新原始日报入库状态**：
   - 逐份获取并释放原子目录锁 `<wiki-root>/.locks/daily-YYYY-MM-DD-<project>.lock/`（无论成功或异常均释放自己持有的锁）。
   - **严禁重命名任何原始日报文件名**，**严禁改写历史正文证据**；仅更新 `Ingest Status`（`ingested` 或 `no-ingest`）、`Ingest Coverage`（保留既有覆盖记录）、`Suggested Ingest Actions` 勾选及各 `Session Entries` 的 `Ingest Status` / `Ingest Result`。
6. **只读一致性校验**：
   - 运行本 Skill 目录下的只读校验脚本 `scripts/verify_ingest.py` 验证所有目标日报无残留 `pending` 且所有更新/新建的 `wiki/` 页面 `[[wikilinks]]` 零断链。
   - 检查业务仓 `git status -sb`，确认业务源码零修改。
7. **知识库本地自动 `commit`（不 `push`）**：
   - 若未指定 `不 commit`，且 `/Volumes/ysc-External/workspace/frontend-wiki` 为 Git 仓库：仅 `git add` 本次新建与修改的知识库文件（保留仓库中可能存在的其他无关改动），执行本地 `git commit`（如 `docs(wiki): ingest <project> 日报并对照 master 核实`）。**严禁执行 `git push`**。
8. **汇报结果**：列出入库统计（`ingested` / `no-ingest`）、更新的 Wiki 页面、对照主干核实出的关键差异/更正项、校验结果与本地 commit 哈希。

## 硬性边界

- 严禁修改任何业务源码，严禁对业务仓库运行构建、测试、lint、类型检查或 Git 写操作。
- `ingested` 仅表示知识入库，不代表功能测试或线上验收通过。
