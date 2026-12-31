---
name: wiki-daily
description: >-
  整理并归档当前会话窗口的工程日报到共享前端知识库 raw/daily-logs/。仅在用户显式调用 /wiki-daily、$wiki-daily 或要求整理、编写、补充当前窗口日报时使用；讨论规则或配置 Agent 时不触发。
---

# 整理当前会话日报

本 Skill 为共享前端知识库写日报的快捷入口，命名、兼容、入库状态与写入锁细则以知识库文件为唯一维护源，不得用记忆代替。

## 执行步骤

1. **实际读取知识库规约与模板**（只读，按顺序）：
   - `/Volumes/ysc-External/workspace/frontend-wiki/AGENTS.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/AGENT_ENTRY.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/templates/daily-log.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/raw/daily-logs/README.md`
   - `/Volumes/ysc-External/workspace/frontend-wiki/wiki/index.md`
2. **确认项目、实际分支与归档日**：结合工作区和本窗口实际操作定位规范项目标识与完整分支名；默认以整理当天（`Asia/Shanghai`）为归档日；若工作涉及多个项目或分支，分别归档。
3. **提炼本窗口增量**：仅记录本窗口实际可见的工作、涉及文件/真实接口、确认的结论与决策、实际执行过的验证与未验证边界、下一步交接点；不虚构其他窗口对话，不把“已记录”写成“已验收”。
4. **加锁读改写归档**：
   - 按 `AGENTS.md` `Concurrent Writers` 获取原子目录锁 `/Volumes/ysc-External/workspace/frontend-wiki/.locks/daily-YYYY-MM-DD-<project>.lock/`（写入 owner 与时间；任何异常分支均须释放自己持有的锁）。
   - 拿锁后按项目、完整分支名及归档日重新检索（兼容旧文件名与旧混合日报）：同项目/分支/归档日已有文件则追加，无则按 `raw/daily-logs/YYYY-MM/第N周日报/YYYY-MM-DD-<project>-<branch-key>-daily.md` 新建。
   - 在 `Session Entries` 追加本窗口条目，更新当天简要汇总、交接点与待办，将新增条目及整体 `Ingest Status` 标为 `pending` 并保留先前 `Ingest Coverage`。
5. **回复实际结果**：明确给出真实保存的绝对路径、新建还是追加、是否同步了 `wiki/` 及稳定知识候选；未真正落盘前不得声称已保存。

## 硬性边界

- 仅整理日报时：未获用户明确要求**不更新 `wiki/`**，不改业务源码，不主动运行构建、测试、lint、类型检查或 Git 同步/提交。
- 外接盘或权限受阻时保留准备好的内容并如实说明未保存，绝不在项目内另建替代目录。
