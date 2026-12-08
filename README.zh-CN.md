<div align="center">
  <img src="public-docs/assets/omnidcc-icon.png" alt="OmniDCC" width="120" height="120" />
  <h1>OmniDCC</h1>
  <p><a href="README.md">English</a> | <strong>简体中文</strong></p>
  <p>
    面向 <strong>Houdini、Nuke 与 Maya</strong> 的本地 MCP 制作助手，让 Claude、Codex、Antigravity 等支持 MCP 的 AI 助手直接操作本地 DCC 软件，并在制作过程中持续沉淀可复用的规范与经验。
  </p>
  <p>
    <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12%2B-blue" alt="Python 3.12+" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
    <a href="https://github.com/Zylvia-lin/OmniDCC/stargazers"><img src="https://img.shields.io/github/stars/Zylvia-lin/OmniDCC?style=flat" alt="GitHub stars" /></a>
  </p>
  <p>
    <a href="#核心特性">核心特性</a> ·
    <a href="#工作链路">工作链路</a> ·
    <a href="#快速开始">快速开始</a> ·
    <a href="#文档导航">文档导航</a> ·
    <a href="CONTRIBUTING.md">贡献指南</a> ·
    <a href="#联系方式">联系作者</a>
  </p>
</div>

> [!NOTE]
> **关于本地知识库与使用预期**：OmniDCC 学习沉淀的所有个人规范、工艺经验与模块手册均**仅保存在用户本机**（`data/` 目录），**工具本身不内置、也不提供预置的知识数据**。因此，**初期使用时与大多数常规 DCC MCP 工具无异**；随着你在日常制作中长期使用、纠错反馈并持续积累（配合 Dream 定期整理），本地知识库会越来越贴合你的个人习惯与工作流，用得越久越好用。

## 核心特性

- **Houdini 制作（`omnidcc-houdini`）**：基于 `fxhoudinimcp` 提供节点构建、参数调整、`$HIP` 路径与 File Cache 规范校验，以及原生 Render View 单帧核验。
- **Nuke 合成（`omnidcc-nuke`）**：独立 MCP 服务入口，支持多窗口会话发现与切换、节点与树状布局整理、Viewer 检查，以及跨软件渲染问题反馈。
- **Maya 灯光与渲染（`omnidcc-maya`）**：支持显式会话选择，接入 Arnold / Redshift 灯光、HDRI、照明连接与单帧渲染，兼容 Python 2 / 3 桥接。
- **受控制作流程**：通过任务门禁锁定目标工程与会话端口，要求先核对规范与方案再执行修改，并在交付前完成结构与画面核验。
- **轻量经验沉淀**：将个人制作规范、常用工艺与排错经验沉淀为轻量知识，并自动整理为模块手册，便于跨项目复用。
- **外部模板库联动（可选，仅特效制作）**：仅针对特效制作场景，支持直连 [FX Template](https://github.com/Zylvia-lin/FX-Template)，在对话中按关键词或标签检索现成特效工程与 HDA 模板。

## 工作链路

整个 OmniDCC 以 **MCP 宿主助手** 为规划与视觉判断核心，通过 **任务门禁、三端 DCC 桥接与本地知识库** 形成“需求分流 → 受控制作与审片 → 经验沉淀回流”的闭环：

![OmniDCC 工作链路](public-docs/assets/agent-workflow.svg)

## 支持软件

主要安装与使用面向 **Windows + MCP 宿主**，需预先准备 Python 3.12+、Git、uv 及对应 DCC 软件与许可证：

| 软件 / 入口 | 默认桥接端口 | 说明 |
| --- | --- | --- |
| Houdini / `omnidcc-houdini` | `18186` | 需安装 Houdini 并至少启动一次（已验证 20.0.751 / 22.0.466） |
| Nuke / `omnidcc-nuke` | `8187` | 需 Nuke 11.0+，多窗口自动分配端口 |
| Maya / `omnidcc-maya` | `18770..18789` | 独立可选安装，支持 Arnold / Redshift 与 Python 2 / 3，详见 [Maya 接入说明](public-docs/maya.md) |

## 快速开始

> [!IMPORTANT]
> **唯一受支持的安装入口（供用户与所有 AI 助手遵守）**
> - 安装 OmniDCC **必须且只能**通过根目录 **`Install-OmniDCC.bat`** 或执行 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1`（建议先加 `-Plan` 预览）。
> - **严禁绕过安装入口**：不要自行使用 `pip install`、单独 `uv sync` 代替安装，不要手动拼接/覆盖 MCP 配置，也不要手动拷贝 DCC 插件文件。
> - **已安装的 DCC MCP 插件直接复用、不覆盖**：若本机 Houdini / Nuke / Maya 的 MCP 桥接插件已安装，安装脚本会自动检测并直接复用，不会覆盖现有插件（仅在用户明确要求并传入 `-ForceReinstallPlugins` 时才覆盖重装）。

### 1. 克隆仓库并预览安装计划

```powershell
git clone https://github.com/Zylvia-lin/OmniDCC.git
cd OmniDCC

# 可选：仅预览安装路径与变更，不修改本机配置
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Install-OmniDCC.ps1 -Plan
```

### 2. 一键安装

保存当前工程并关闭 Houdini / Nuke 后，双击根目录 **`Install-OmniDCC.bat`**（或在终端运行 `.\scripts\Install-OmniDCC.ps1`）。使用 Antigravity 等支持插件包的宿主时，可参考 [插件包安装方式](public-docs/一键安装.md#插件包安装方式antigravity-等宿主) 将三端 MCP 统一配置在 `OmniDCC` 插件下。

### 3. 启动并开始对话

重启对应 DCC 软件与 MCP 宿主，新建对话即可开始协作，例如：

> 使用 omnidcc。先检查 Houdini 和 Nuke 的连接，读取制作规范与已有经验。项目名为“测试项目”，镜头为 sh010。

OmniDCC 启动时使用本机已安装的版本。升级时手动更新仓库并按需重新运行 **`Install-OmniDCC.bat`**，再重启宿主与对应的 DCC。详见 [仓库更新后的升级流程](public-docs/一键安装.md#仓库更新后的升级流程)。

### 可选：搭配 FX Template 模板库（仅特效制作）

如果是特效制作场景，需要管理和复用现成的特效工程、HDA、贴图与视频预览，可配合安装 [FX Template](https://github.com/Zylvia-lin/FX-Template)。按其文档启动本地桌面端后，即可在对话中直接按名称或标签检索已发布的特效工程模板。

### 知识整理（Dream）与训练调优

经验积累一段时间后，可以通过 **Dream** 机制（`omnidcc_dream_memory`，先 `preview` 再 `apply`）合并重复条目、解决冲突并刷新模块手册。**OmniDCC 不会在后台自动执行 Dream**，需要你在需要时**手动在对话中要求执行**（例如：“执行一次 OmniDCC Dream 整理”），或在 MCP 宿主 / 系统中**自行创建定时任务**定期触发。

关于如何从空白知识库起步，系统化完成规范注入、只读拆解、反馈提纯、Skill 复盘、Dream 整理与工具面/语义检索调优，请参阅 [训练与调优方案](public-docs/训练与调优方案.md)。

## 本地开发

> [!NOTE]
> 以下命令**仅用于本地二次开发与运行测试，不是安装方式**。安装 OmniDCC 请务必使用 [快速开始](#快速开始) 中的唯一入口。

运行数据库、会话登记与生成的模块手册默认保存在项目本地 `data/` 目录（已由 `.gitignore` 忽略，不上传 Git）。每位用户默认从空白记忆库开始，按自己的制作习惯沉淀模块手册；Git 仅保留基础规范与可选的共享摘要入口（`src/omnidcc/shared_experiences.json`，默认为空）。[数据与共享说明](public-docs/使用指南.md)

```powershell
uv sync --frozen
uv run omnidcc --version
uv run ruff check src tests scripts
uv run pytest --basetemp=.tmp/pytest
```

如需同时安装 Nuke 相关依赖，可使用 `uv sync --frozen --group nuke`。代码规范与贡献方式见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 文档导航

- [全部文档索引](public-docs/README.md)（[English Docs](public-docs/en/README.md)）
- [使用指南](public-docs/使用指南.md)
- [训练与调优方案](public-docs/训练与调优方案.md)
- [Windows 一键安装](public-docs/一键安装.md)
- [Nuke 接入说明](public-docs/Nuke接入与独立学习.md)
- [Maya 接入说明](public-docs/maya.md)
- [Render View 单帧核验接口](public-docs/RenderView单帧核验接口.md)
- [上游依赖基线](public-docs/上游依赖.md) · [依赖许可证清单](public-docs/依赖许可证清单.md)

## 许可证与致谢

OmniDCC 原创代码采用 [MIT License](LICENSE)。集成或引用的第三方代码保留原作者版权、许可证与声明，详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

特别感谢以下开源项目：
[fxhoudinimcp](https://github.com/healkeiser/fxhoudinimcp)、[JTCHE/houdini-mcp](https://github.com/JTCHE/houdini-mcp)、[kleer001/houdini-mcp](https://github.com/kleer001/houdini-mcp)、[kleer001/nuke-mcp](https://github.com/kleer001/nuke-mcp)、[AutoMaya](https://github.com/CallMeParams/automaya-mcp)、[chadrik Maya MCP](https://github.com/chadrik/maya-mcp-server) 与 [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)。

## 联系方式

- 作者：[Zylvia-lin](https://github.com/Zylvia-lin)
- 微信：`718422052`
- 邮箱：[mlinchun@icloud.com](mailto:mlinchun@icloud.com)
- 问题与建议：[GitHub Issues](https://github.com/Zylvia-lin/OmniDCC/issues)
