## Antigravity 知识库会话自动命名

- 仅在 Antigravity 环境（`ANTIGRAVITY_LS_ADDRESS`、`ANTIGRAVITY_CSRF_TOKEN`、`ANTIGRAVITY_CONVERSATION_ID` 均存在）生效，按内置 `conversations` 技能调用本机 `ConversationService` 维护当前会话标题，不影响对业务源码与知识库的只读边界。
- 触发“读取当前项目的知识库索引和最近日报”（含同义请求）并在确认实际分支、完成读取后，先调用 `GetConversation` 检查 `annotations.title`（注：新会话首轮系统自动生成的标题也可能写入 `annotations.title`，例如“读取项目知识库与日报”）：
  - 若 `annotations.title` 为空，或在本会话首轮读取时仍为系统自动生成的无日期泛化标题（仅概括“读取知识库/索引/日报”），则调用 `UpdateConversation` 设为 `MM-DD [当前分支] 读取项目知识库`（日期取 `Asia/Shanghai` 当天，如 `12-29 [master] 读取项目知识库`）；若非 Git 目录、分离 HEAD 或多仓库无法唯一确定分支，则退化为 `MM-DD 读取项目知识库`。
- 本会话内由 Agent 执行切换/新建分支后，或再次触发上述读取且检测到分支变化时，仅当 `annotations.title` 符合自动格式（`MM-DD [旧分支] 读取项目知识库` 或 `MM-DD 读取项目知识库`）才保留原 `MM-DD` 并同步更新为 `[新分支]`；若已被用户手动改为其他标题，则不覆盖。
- 若本机会话接口调用失败或权限受阻，不绕过权限，如实说明未更新会话标题，不阻断主流程。
