# Maya Lighting, Shading & Rendering Aesthetic Checklist

> **Usage**: Diagnostic aid for `omnidcc-visual-critique`. Consult only the sections that relate to a criterion from the user's requirements or references; do not run the full list or raise unrequested aesthetic goals as required fixes.

The goal of lighting critique is evaluating **dimensionality, spatial depth, physical believability, and mood**—not merely confirming "the asset is lit." Use the dimensions below that relate to the user's lighting requirements or reference when reviewing a `render_maya_frame` output.

## 1. Value Hierarchy (Light-to-Dark Reading)

- **Core Test**: Mentally desaturate the frame to a grayscale thumbnail—does the eye land on the hero subject within one second?
- **Warning Signs**: Foreground, hero, and background share the same mid-gray luminance (flat lighting), or an irrelevant background element outshines the hero.
- **Fix Direction**: Anchor the brightest and darkest regions deliberately; suppress non-focal illumination via light decay, flags/gobos, or selective `set_maya_light_link`.

## 2. Key / Fill / Rim Light Ratio

- **Warning Signs**: Even illumination from all directions leaving geometry flat, or crushed pure-black shadows with zero form readability.
- **Criteria**:
  - **Key**: One dominant light direction and shadow angle sculpting a clear terminator (typically 30°–60° off camera axis).
  - **Fill**: Noticeably weaker than Key (typically 3:1 to 8:1 Key:Fill depending on drama), gently lifting shadow structure without flattening Key shadows.
  - **Rim / Kicker**: Separates hero silhouette from a dark background without wrapping the entire outline in a uniform white sticker edge.
- **Fix Direction**: Use `inspect_maya_light` to verify real `intensity`/`exposure` (respecting Arnold vs. Redshift native units) and light size (larger area = softer shadows, smaller = crisper).

## 3. Color Temperature Contrast & Environment Coherence

- **Warning Signs**: Every light is pure white `(1,1,1)` producing a sterile plastic look, or oversaturated tints turning the shot into a neon box.
- **Criteria**: Restrained warm/cool contrast (e.g., warm key + cool sky/ambient fill, or cool moonlight + warm practicals) separates planes and materials. HDRI sun direction and tint must match key light logic—no contradicting cool overhead sun with warm ground bounce.
- **Fix Direction**: Verify HDRI colorspace (linear EXR/HDR must be Raw/ACEScg, never sRGB); use Kelvin temperature or subtle hue shifts instead of high-saturation RGB tints.

## 4. Contact Shadows & Grounding

- **Warning Signs**: Assets appear to "float" above the floor or contact surface, lacking dark contact occlusion.
- **Criteria**: Clear dark contact shadows and subtle reflected bounce color right where objects meet supporting surfaces.
- **Fix Direction**: Check Key light shadow flags and whether oversized lights are washing out tight contact shadows; verify geometry placement, ground roughness, and GI bounce depth.

## 5. Specularity & Roughness Breakup

- **Warning Signs**: Every surface reads like uniform semi-matte plastic or wet paint with harsh, unbroken highlights.
- **Criteria**: Clear roughness contrast across materials (crisp metallic specular vs. soft fabric/stone diffuse); highlights roll off smoothly with micro-breakup instead of clipping into flat white slabs.

## 6. Sampling Noise & Fireflies

- **Stage Awareness**: Draft lighting permits low-sample noise as long as ratios, shadow directions, and color relationships read clearly. Final frames must be checked for shadow diffuse noise, transmission/SSS noise, and isolated bright fireflies.
- **Fix Direction**: Identify the exact noisy component (direct specular vs. indirect GI vs. volume) instead of blindly maxing global AA samples and causing render timeouts.
