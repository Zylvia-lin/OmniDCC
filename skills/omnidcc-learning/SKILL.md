---
name: omnidcc-learning
description: 当用户在 DCC 制作对话中提出长期规范、纠正结果、排错解决、确认有效方法，或要求从已有工程只读拆解提炼经验时，提炼跨项目可复用的通用经验并自动同步到模块手册。不保存工程、贴图或截图等项目文件。
---

# 通用经验沉淀指南

用户不需要额外说“记住”。当前宿主助手在看到明确的长期要求、排错解决、纠错或最终确认时，直接按本流程提纯**通用经验**。

> **核心边界**：**经验归 OmniDCC（特效工程资产可选归外部特效模板库 FX Template）。**
> 工程、贴图、渲染序列和预览归制作目录管理。提炼时使用可迁移的规范、工艺、节点骨架和排错方法。用户原话与来源留在本机缓存，Git 只共享审阅过的通用经验摘要。

## 入库质量红线（脱敏与高信噪比）

写入任何经验前必须完成脱敏与精炼：
1. **禁止写入项目私货**：去除客户项目名、镜头号、本机盘符绝对路径（`C:/...`、`F:/...`、`//Desktop-...`）与具体工程文件名；统一使用 `$HIP/...` 或通用节点/角色描述。
2. **禁止固化单镜头魔数**：记录调节原理、组合平衡思路与验证方法，不把单个镜头的绝对增益/位移/出生率写死为通用预设。
3. **单条精炼**：正文控制在 150–600 字，写清 `applies_when`（适用与不适用边界）、`method`（核心步骤/节点骨架/表达式）和 `reason`（底层原理与注意项）。
4. **不凑数入库**：若本轮只是普通镜头交付、未产生新的跨项目通用经验，无需强行写入；若成品工程本身值得原样复用，提醒用户直接发布到外部 FX Template 模板库。

## 1. 用户提出长期规范（Rule）

1. 区分长期规范与仅当前镜头的临时调整；只有明确要求才入规范库。
2. 先读 `omnidcc_get_production_rules`（有 `omitted_rules` 按 `next_offset` 翻页，`detail_required` 用 `omnidcc_get_user_rule` 展开）。
3. 调用 `omnidcc_record_user_rule` 保存精炼规则、真实 `user_quote`、来源、作用域（默认 `global`）、适用软件（`all` / `houdini` / `nuke` / `maya`）及 `expected_revision`。
4. 不覆盖更晚要求，不把模型建议伪装成用户原话。

## 2. 排错解决或现场验证出通用工艺（Recipe / Pitfall）

当前助手先读 `omnidcc_get_module_catalog(software=...)`，按实际操作和方法的复用场景选择模块。任务可以涉及多个模块，每条经验只标它真正适用的模块。独立方法分别提炼。只有整个软件通用的经验才单独使用 `general`，`unclassified` 留给旧记录。

| 软件 | 按实际工作归类 |
| --- | --- |
| Houdini | 几何与属性处理 `sop`，VOP 节点编程 `vop`，DOP 求解网络 `dop`，粒子 `particles`，烟火 `pyro` |
| Nuke | 补光与重打光 `lighting`，通道与 AOV 分层 `layers`，调色与色彩管理 `color`，一般合成 `compositing` |
| Maya | 建模与拓扑 `modeling`，动画与关键帧 `animation`，绑定与蒙皮 `rigging`，灯光 `lighting` |

每个模块写入本机 `modules/global/<software>/<module>.md`。例如 Pyro 烟火造型进入 `houdini/pyro.md`，只有方法也涉及可复用的 DOP 求解设计时才同时选择 `dop`。

当在当前 DCC 会话中定位并解决了一个通用问题，或验证了一套可迁移的制作思路时：
1. 调用 `omnidcc_submit_experience`（默认 `project_dependent=False`、`project_id="__global__"`、`case_id=""`、`reuse_scope="global"`）：
   - 明确填写 `software`（`houdini` / `nuke` / `maya`）与 `modules`（从 `omnidcc_get_module_catalog` 选择 1–4 个，不用 `unclassified`）。
   - 选对 `kind`：`workflow`（通用工艺配方）、`troubleshooting`（排错避坑）、`compositing` / `lighting` / `render`（视觉平衡与管线策略）、`preference`（操作偏好）。
   - 如实标注 `source_type`：用户明确提出用 `user`，现场观察用 `observed`。正式任务通过 `omnidcc_finish_task` 且用户明确认可后，先用同一 `omnidcc_task_id` 记录 `accepted` 反馈，再用该 ID 提交现场观察并刷新模块手册。其余观察与 `inferred` 推测先进入 `candidate`。同一观察可在满足验收条件后补交。
2. 正式入库后检查返回的 `module_guides.state`，如出现 `pending_rebuild` 须报告并调用 `omnidcc_refresh_module_guides` 修复。

## 3. 制作过程中的纠错轨迹与最终确认

1. **过程纠错**：调用 `omnidcc_record_feedback` 记录 `effect_type`、`attempt_id`、`software`、`modules`、问题、实际调整、原因、结果与用户原话；未确认保持 `pending` / `improved` / `failed`。
2. **用户明确认可**：
   - 确认当前任务已通过 `omnidcc_finish_task`（无需归档工程，直接凭保存、结构检查与真实画面观察完成验收）。
   - 携带同一 `omnidcc_task_id` 将反馈更新为 `outcome="accepted"`（`case_id` 留空，不保存工程或截图）。
   - 调用 `omnidcc_finalize_learning` 提纯跨项目通用的 `method`、`reason`、`applies_when`。如果提炼出的技巧适用范围比反馈更窄，传入该条经验的 `modules`，由工具刷新对应手册。
3. 修改旧反馈会自动停用由旧版本派生的经验，防止重复旧错。

## 4. 从已有工程只读拆解并提炼经验

当用户希望从已有工程（`.hip` / `.nk` / `.ma` / `.mb`）总结可复用经验时，严格遵循**先征得允许、只读不改、确认后入库**流程：

1. **请求用户授权（禁止擅自切工程）**：
   - 先核对目标工程路径与当前 DCC 会话状态；若当前窗口已打开其他工程或存在未保存改动，先明确提示用户。
   - 向用户说明将**只读打开目标工程用于学习总结（不修改节点、不渲染、不保存覆盖）**，等待用户明确允许后再执行打开操作。
   - 若为纯文本工程（`.nk` / `.ma`）且无需现场检查，可直接离线读取文本分析，避免打断当前 DCC 会话。
2. **获批后自动打开并只读拆解**：
   - 用户允许后，若目标工程尚未打开，先按门禁登记目标工程（`omnidcc_begin_task(kind="quick_tweak", scene_path=<目标工程路径>, ...)` 与 `omnidcc_prepare_task_brief`），再携带 `omnidcc_task_id` 调用 `load_scene`（Houdini / Maya）或 `load_script`（Nuke）自动加载；全程仅调用只读工具，严禁修改或保存原工程。
   - 按软件只读拆解节点骨架、核心参数逻辑与排错设计：
     - **Houdini**：`get_scene_summary`、`get_network_overview`、`get_node_info`、`get_wrangle_code`、`get_parameters` 等。
     - **Nuke**：`get_script_info`、`get_node_info`、`find_nodes_by_type` 等（或直接解析 `.nk` 文本）。
     - **Maya**：`get_maya_scene_info`、`list_maya_lights`、`inspect_maya_light` 等（或直接解析 `.ma` 文本）。
3. **脱敏总结与确认入库**：
   - 按「入库质量红线」去除项目名、镜头号、本机/UNC 绝对路径与单镜头写死数值，先向用户展示结构化的经验草案（`software`、`modules`、`kind`、`applies_when`、`method`、`reason`）。
   - **用户明确确认后**：通用工艺/排错用 `omnidcc_submit_experience(source_type="user", ...)` 正式入库（`active`）并刷新对应模块手册；长期规范用 `omnidcc_record_user_rule` 记录；检查 `module_guides.state`，如为 `pending_rebuild` 及时修复。
   - 未经用户确认的拆解结论若需暂存，仅以 `source_type="observed"` 或 `"inferred"` 保留为 `candidate` 候选，不直接写入正式模块手册；若成品工程本身值得原样复用，提醒用户发布到外部 FX Template 模板库。
4. **收尾自动关闭学习打开的 DCC 进程**：
   - 学习拆解与入库/收尾完成后，**自动关闭本次为学习而启动的所有 DCC 进程**（如无头 `hython`、临时 Houdini/Maya/Nuke 实例），释放内存与 License。
   - 优先调用对应停止工具（如 `stop_houdini`）；若因启动超时等未被 MCP 纳入托管列表但确认为本次拉起的 PID，核实进程名后按 PID 清理。严禁关闭用户原本已打开的工作窗口。

## 5. 再次制作时召回知识与检索模板

- **经验召回**：开工优先调用 `omnidcc_prepare_task_brief(task_id=...)` 一次读取 `production_rules`、模块手册 `module_knowledge` 与 `memory_matches`；遇 `reference_hint.has_matches=true` 时按同条件以 `include_candidates=true` 查看候选参考。
- **特效工程模板检索（仅特效制作）**：特效制作需要复用现成特效工程、HDA 或节点资产时，调用 `omnidcc_search_published_templates` 搜索外部 FX Template 特效模板库，不在 `omnidcc/data` 维护重型效果卡。

## 6. 阶段整理知识记忆（Dream）

> **触发说明**：Dream 不会在后台自动运行，需由用户在需要时**手动触发**，或由用户在宿主/系统中**自行创建定时任务**定期执行。

有新经验积累或发现重复/冲突条目时执行整理：
1. `omnidcc_dream_memory(mode="preview", software=..., module=..., cursor=...)` 分页预览；用 `omnidcc_get_memory` 核对全文与冲突。
2. 提交 `merge` / `refine` / `split` / `conflict` / `supersede` 动作（带当前 `snapshot` 与 `mode="apply"`）。为每个新产出的经验填写该方法对应的 `modules`。
3. 确认返回的 `module_guides.state` 同步完成；必要时可用 `omnidcc_undo_dream(run_id)` 回滚。
