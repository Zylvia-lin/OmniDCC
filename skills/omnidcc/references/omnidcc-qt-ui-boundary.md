---
name: omnidcc-qt-ui-boundary
description: Bounded Qt UI automation protocol for legacy DCC plugins and modal dialogs that lack Python APIs. Enforces native-API-first, window-scoped inspection, and explicit verification.
---

# Bounded Qt UI Automation Protocol

Some legacy third-party VFX plugins, license dialogs, or custom studio panels in **Houdini**, **Maya**, and **Nuke** do not expose a Python/MEL/HOM API. Use this protocol **only as a last resort** when no native MCP tool or script API can complete the step.

> **Core Safety Boundary**:
> 1. **Native API First**: Never click a Qt button for an operation that has a typed MCP tool or native Python API.
> 2. **DCC-Window Scoped Only**: Never scan or click outside the target DCC application's own Qt widget tree (`QApplication.topLevelWidgets()`). Full-desktop automation is forbidden.
> 3. **Task-Gated & Audited**: Any UI action that mutates scene state, triggers renders, or writes files must run under an active `omnidcc_task_id` and explicit user approval for destructive/irreversible dialogs.

## 1. Five-Step Execution Loop (`snapshot -> find -> act -> wait -> verify`)

1. **Snapshot**: Inspect the target DCC's active Qt top-level windows and visible child widgets (`objectName`, `windowTitle`, widget class, enabled/visible state). Never guess widget coordinates.
2. **Find**: Locate the target control using stable selectors in priority order:
   - Exact Qt `objectName`
   - Unique `(windowTitle, widgetClass, text/label)` combination
   - Refuse to act if multiple ambiguous controls match; report candidates to the user.
3. **Act**: Perform the minimal scoped Qt action (`click`, `setCurrentText`, `setValue`, `setChecked`) on the verified widget reference on the DCC main thread.
4. **Wait**: Wait for the expected state transition (dialog closed, status label updated, or scene node created) with a bounded timeout. Never use blind long sleeps.
5. **Verify**: Confirm the outcome via **native DCC state** (e.g., `list_maya_nodes`, `get_node_info`, `get_script_info`)—not just by assuming the click succeeded.

## 2. Modal Dialog & Crash Guardrails

- If an unexpected modal dialog (e.g., overwrite prompt, license warning, unsaved-changes dialog) blocks execution, **stop and report the exact dialog title and text to the user** instead of auto-dismissing it.
- Never bypass confirmation dialogs that discard unsaved work or overwrite production files unless the user explicitly authorized it in the current task.

## 3. Recording Verified UI Paths

When a legacy plugin's Qt widget path (`windowTitle` + `objectName` + verification check) is confirmed stable across sessions, distill the **sanitized widget locator pattern** into OmniDCC memory (`omnidcc_submit_experience(kind="workflow", ...)`) so future tasks do not need to re-explore the widget tree.
