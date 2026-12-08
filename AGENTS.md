# 项目协作要求

- 对话使用中文。
- 所有浏览器操作使用 Chrome DevTools，默认使用可视浏览器。
- 开发期间默认在 `main` 分支工作，保留用户已有改动。
- 未经用户最终明确确认，不得向 `master` 或 `main` 合并，也不得推送主分支。
- 当前仓库已有主分支名为 `main`；不要自行重命名或创建替代主分支。最终合并目标以用户确认为准。
- 修改应保持简单、范围明确，并完成与改动相应的验证。

# 安装铁律（供所有 AI 助手 / 自动化安装遵守）

- **唯一安装入口**：安装本项目**必须且只能**通过根目录 `Install-OmniDCC.bat` 或 PowerShell 运行 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1`（建议先带 `-Plan` 预览，再正式执行）。
- **严禁绕过入口**：不得自行执行 `pip install`、单独 `uv sync` 代替安装，不得手写/覆盖宿主 MCP 配置文件，也不得手动拷贝或修改 DCC 插件目录。
- **已有 DCC MCP 插件禁止覆盖**：如果目标机器上 Houdini / Nuke / Maya 的 MCP 桥接插件已经安装，安装流程必须直接复用现有插件，不得覆盖重装（除非用户显式要求强制重装并传入 `-ForceReinstallPlugins`）。
