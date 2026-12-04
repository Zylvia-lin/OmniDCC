# Nuke Compositing Realism & Aesthetic Checklist

> **Usage**: Diagnostic aid for `omnidcc-visual-critique`. Consult only the sections that relate to a criterion from the user's requirements or references; do not run the full list or raise unrequested aesthetic goals as required fixes.

80% of "fake comp" giveaways hide in dark shadows, edges, and optical mismatches that look passable at default exposure. When a criterion concerns integration, edges, or black levels, run the Viewer diagnostic pass via `set_nuke_viewer_state` + `capture_nuke_viewer` before judging it.

## 1. Viewer Diagnostic Pass (for Integration / Edge / Black-Level Criteria)

1. **Default Exposure (`gain=1.0, gamma=1.0, channels="rgb"`)**: Evaluate overall composition, lighting integration, and focal balance.
2. **Shadow / Black-Level Check (`gain` boosted to `4.0–8.0` or `gamma` to `1.8–2.2`)**: Exposes CG vs. plate **black-level mismatches, shadow tint shifts (green/magenta/crushed black)**, and hidden noise.
3. **Highlight Check (`gain` lowered to `0.15–0.25`)**: Reveals hard highlight clipping (flat white/color blocks) and whether emissive cores preserve intensity gradients.
4. **Single-Channel Check (`channels="alpha"`, plus `red`/`green`/`blue` as needed)**: Checks for hard/soft/dirty Alpha mattes and per-channel grain matching against the plate.
5. Reset the Viewer to defaults (`gain=1.0, gamma=1.0, channels="rgb"`) after inspection.

## 2. 10-Point Anti-Fake Production Checklist

| # | Check | Typical CG Giveaway | Common Nuke Fix Direction |
|---|---|---|---|
| 1 | **Black Level & Tint** | CG blacks are darker (crushed) or milkier than the plate's deepest shadows, or tinted opposite to ambient light | Before `Premult`, adjust `Grade` `lift`/`blackpoint` or `Toe` on CG to match plate shadow RGB |
| 2 | **Highlight Roll-off** | Emissive FX or speculars clip sharply into flat white with jagged edges | Check for premature `Clamp`; use `SoftClip` or multi-tier exponential `Glow` (wide low-mix + tight high-mix) to preserve core gradation |
| 3 | **Premult / Unpremult Edges** | Dark, bright, or dirty semi-transparent fringes appear around graded elements | Place every `Grade`/`ColorCorrect` inside `Unpremult` → grade → `Premult` (or enable the node's `unpremult` toggle) |
| 4 | **Despill** | Residual green/blue screen spill on edges, or over-despilled gray/dark fringes | Tune `Keylight`/`HueCorrect` despill and add subtle background-tinted spill replacement |
| 5 | **Edge Integration** | CG silhouette looks sharper than live-action edges ("cutout sticker" look) | Match plate optical sharpness with subtle `EdgeBlur` / `Blur` (0.3–1.2px) |
| 6 | **Light Wrap** | Hard opaque edge under strong backlight, or excessive LightWrap washing out silhouette contrast | Extract only bright background highlights for restrained `LightWrap` (low mix + soft diffuse) while keeping dark silhouette crisp |
| 7 | **Optical Consistency** | CG is razor-sharp with zero motion blur, ignoring plate DOF, distortion, CA, or vignette | Add `ZDefocus`/`Defocus`, `VectorBlur`/`MotionBlur`, and match subtle plate chromatic aberration and lens distortion |
| 8 | **Grain / Noise Match** | Plate has film/CMOS grain while CG surfaces look suspiciously smooth and clean | Apply `Grain2` / `ScannedGrain` masked to CG Alpha at the end of the comp chain; compare grain size and intensity per R/G/B channel |
| 9 | **Atmospheric Depth** | Distant smoke/CG has the same contrast as foreground elements, flattening depth | Use Z-depth to gently lift distant blacks, reduce contrast, and blend ambient haze tint |
| 10 | **Hierarchy & Palette** | Full-frame oversaturated FX steals focus and drowns the subject | Pull back secondary saturation and luminance so peak contrast and warm/cool tension sit on the narrative focal point |
