---
name: wiki-read
description: >-
  读取当前项目的共享前端知识库索引、已知问题与当前实际分支最近日报，并在读取完成后按当前 Agent 全局规则执行会话自动命名。仅在用户显式调用 /wiki-read、$wiki-read 或要求读取当前项目知识库索引和最近日报时使用；讨论规则或配置 Agent 时不触发。
---

# 读取项目知识库索引与最近日报

本 Skill 为共享前端知识库上下文读取的快捷入口，具体规约以知识库文件为唯一维护源，不得用记忆代替。

## 执行步骤

1. **实际读取知识库入口规约**（只读，按顺序）：
   - `/Volumes/ysc-External/workspace/frontend-wiki/AGENTS.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/AGENT_ENTRY.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/templates/daily-log.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/wiki/index.md`
2. **只读确认实际仓库与分支**：确认当前工作区项目路径、Git 实际分支（多仓库父目录按涉及的前端项目分别确认）；不执行 `git fetch`、`git pull` 或自动切分支，标明本地远端跟踪信息可能过期。
3. **读取公共项目知识与当前分支最近日报**：
   - 读取对应项目的 `wiki/projects/<project>/<project>-index.md` 与 `<project>-known-issues.md`（若项目有本地 `AGENTS.md` 一并按需读取）。
   - 严格按 `AGENTS.md` 的 `Current Branch Context Retrieval` 仅检索**当前实际分支**的最近交接记录及必要前序/更正记录（兼容旧文件名与混合日报），不推断其他分支关联；仅在用户明确指定其他分支时扩大范围。
4. **执行会话自动命名**：完成分支确认与读取后，按当前 Agent 全局规则维护会话标题（Antigravity 按 `Antigravity 知识库会话自动命名` 调用 `ConversationService`；Codex 按 `Codex 知识库会话自动命名` 调用 `read_thread` / `set_thread_title`）；若接口受阻则如实说明，不阻断主流程。
5. **结构化汇报**：给出实际仓库路径、当前分支、读取范围、项目索引与日报路径（附归档日与已知工作日期）、已完成事项、当前交接点、待办及未验证边界。

## 硬性边界

- 全程纯只读：不修改业务源码或知识库文档，不入库 `wiki/`，不运行构建、测试、lint、类型检查或其他验证命令。
- 外接盘 `/Volumes/ysc-External/workspace/frontend-wiki` 访问受阻时如实说明路径，不绕过权限或另建知识库。
