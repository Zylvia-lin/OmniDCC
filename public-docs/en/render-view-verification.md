# Render View Single-Frame Verification API

OmniDCC provides `omnidcc_render_view_start`, `omnidcc_render_view_status`, `omnidcc_render_view_save`, and `omnidcc_render_view_stop` for single-frame Houdini visual verification.

These tools drive native `hou.IPRViewer` on Houdini's main thread via the upstream bridge without altering ROP parameters or bypassing node/cache tools. Auto-update and IPR preview drafting are disabled by default so the selected ROP renders the exact current frame. An active render is never implicitly replaced by a subsequent `start` call.

## Call Sequence

1. Call `omnidcc_render_view_start` and record the returned `token`.
2. Poll `omnidcc_render_view_status` until rendering finishes.
3. Call `omnidcc_render_view_save`. The tool rejects unfinished renders, expired tokens, changed frames or ROPs, and overwriting existing files unless explicitly allowed.
4. While saving EXR output, OmniDCC computes non-zero pixel counts and non-finite (NaN/Inf) statistics for both RGB and Alpha—never treat mere file existence or non-black RGB as a pass.
5. Expected black frames must be justified by shot timing; active effect frames must additionally verify Alpha and visual quality.

Reconnect the MCP client after updating tools to discover new definitions—Houdini itself does not need a restart (`reload_plugin` does not automatically refresh the host's tool list). Active tasks can invoke all four tools directly over the same gated bridge without restarting Houdini.
