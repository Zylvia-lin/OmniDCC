# Nuke Compositing Realism, Aesthetics & FX Integrity Checklist

> **Usage**: Default composition, aesthetic, and integration guide for `omnidcc-visual-critique` in Nuke. Apply it within the user's stated direction and reference—**always evaluate composition, overall visual appeal, and FX form integrity first, before diving into exposure and technical checks**. Default to reviewing a **single representative frame**; for **final delivery / full sequences (成片)**, review **3 frames (start, middle, end)**.

## 1. Composition, Overall Aesthetics & FX Form Integrity (Check First)

Before touching Viewer gain/gamma, judge the shot at default exposure (`gain=1.0, gamma=1.0, channels="rgb"`) as a finished frame:

1. **Composition, Balance & Visual Flow**: Check focal placement (rule of thirds / visual balance), negative space / breathing room, border framing (no awkward cropping or heavy crowding), and whether FX trajectories/lighting guide the eye toward the hero subject rather than away from it.
2. **Overall Visual Appeal & Mood**: Does the frame feel cohesive, cinematic, and visually appealing—or flat, muddy, oversaturated, or cheap? Compare overall contrast, palette harmony, and mood directly against the user's reference.
3. **Focal Hierarchy**: Does the eye land immediately on the hero subject/action? Ensure secondary FX, background highlights, or heavy glows are not stealing focus or cluttering the frame.
4. **FX Form & Detail Preservation**:
   - Check whether compositing operations (`Glow`, `Grade`, `Blur`, `Clamp`, heavy `LightWrap`) have **destroyed FX silhouette readability, internal density structure, or fine breakup**—turning crisp smoke/fire/energy into a washed-out glowing blob.
   - **Upstream FX Form Check**: If the shot looks bad because the **upstream FX render itself** has weak silhouette, single-frequency uniform noise, rigid geometry, or stiff motion, **call it out explicitly as an upstream FX form issue** (log via `omnidcc_report_render_issue` if applicable). Never try to mask bad FX shape with Nuke exposure or glow tweaks.
5. **Color Harmony & Tonal Separation**: Check warm/cool balance, saturation restraint, and foreground/midground/background depth separation so the frame does not collapse into one uniform mid-tone or neon mess.

## 2. Viewer Diagnostic Pass (Secondary — After Macro Aesthetics)

Once overall aesthetics and FX form are assessed, run Viewer diagnostics via `set_nuke_viewer_state` + `capture_nuke_viewer` to verify integration hygiene:

1. **Shadow / Black-Level Check (`gain` boosted to `4.0–8.0` or `gamma` to `1.8–2.2`)**: Exposes CG vs. plate **black-level mismatches, shadow tint shifts (green/magenta/crushed black)**, and hidden noise.
2. **Highlight Check (`gain` lowered to `0.15–0.25`)**: Reveals hard highlight clipping (flat white/color blocks) and whether emissive cores preserve internal gradation.
3. **Single-Channel Check (`channels="alpha"`, plus `red`/`green`/`blue` as needed)**: Checks for hard/soft/dirty Alpha mattes and per-channel grain matching against the plate.
4. Reset the Viewer to defaults (`gain=1.0, gamma=1.0, channels="rgb"`, single A input, preserving the user's B reference) after inspection.

## 3. 10-Point Anti-Fake Integration Checklist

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
