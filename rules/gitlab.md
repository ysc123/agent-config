## 使用 GitLab MCP 查阅代码库（只读）

- 查阅本地未克隆的后端或关联仓库、查阅远端分支和提交（包括确认最新提交）、查看合并请求（MR）及其改动时，主动使用 `gitlab` MCP。已克隆且目标版本已同步时优先看本地源码，区分工作区未提交改动、本地提交与远端版本。只读查询远端信息不触发本地仓库同步。
- 先按完整仓库路径或 `project_id` 确认项目。路径不明时用 `search_repositories` 或 `list_projects` 查找，核对命名空间，避免同名仓库混淆。
- 用 `list_branches` 或 `get_branch` 确认目标分支和提交号。优先使用用户指定的分支，区分 `master` 与项目实际开发分支（如 `dev-国际官网`）。
- 用 `search_project_code` 定位代码，显式传入 `ref`。搜索不可用时用 `get_repository_tree` 按目标分支查找，再用 `get_file_contents` 指定分支或提交号读取源码。以目标版本的文件内容为准。
- 查变更时用 `list_commits` 传入 `ref_name`，再用 `get_commit_diff` 查看对应 SHA 的差异。查 MR 时用 `get_merge_request` 核对源分支、目标分支和变更清单。小型 MR 可用 `get_merge_request_diffs`，大型 MR 先用 `list_merge_request_changed_files` 获取清单，再用 `get_merge_request_file_diff` 分批读取，说明未覆盖的范围。
- GitLab MCP 仅用于只读查询，不通过它执行远端写操作。不得输出令牌。工具名按客户端实际提供的等效只读接口适配。工具不可用或访问受限时，说明查阅范围和未确认的内容。
