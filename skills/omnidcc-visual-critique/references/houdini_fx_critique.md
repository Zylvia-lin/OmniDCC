# Houdini FX Shape, Scale & Motion Aesthetic Checklist

> **Usage**: Diagnostic aid for `omnidcc-visual-critique`. Consult only the sections that relate to a criterion from the user's requirements or references; do not run the full list or raise unrequested aesthetic goals as required fixes.

Error-free cooking and completed sims do not equal good FX. For motion-related criteria, inspect the key timestamps where the criterion is visible (typically onset, peak silhouette, decay/tail) via Render View or viewport captures, using the dimensions below that apply.

## 1. Three-Tier Scale Breakup (Primary / Secondary / Tertiary)

- **Warning Signs**: Uniform single-frequency noise blobs, evenly scattered sand, or one mushy volume with no macro thrust and no close-up detail.
- **Criteria**:
  - **Primary**: Bold macro silhouette, major billows, or main energy beam driving visual direction and force.
  - **Secondary**: Clumps, wisps, vortices, and secondary splashes breaking up the macro edge.
  - **Tertiary**: Fine sparks, micro-filaments, thin smoke tendrils, and localized high-frequency breakup at fast edges (accent only—never overpower primary form).
- **Node Direction**: Disable high-frequency noise first to lock low-res macro silhouette and timing, then layer multi-frequency Curl Noise, Turbulence, Shredding, or tiered secondary emitters.

## 2. Silhouette Readability & Negative Space

- **Warning Signs**: FX collapses into an even glowing blob or mechanical cylinder/torus/sphere with zero internal structure or breathing room.
- **Criteria**:
  - Motion direction and form remain instantly readable at thumbnail scale.
  - Clear **density contrast and negative space** inside the form instead of 100% uniform fill.
- **Node Direction**: Break primitive emitter outlines with density noise, velocity thresholds, and angular falloff masks; remap `pscale` and `Alpha` by `age`/`density`/`speed` to create clumping and gaps.

## 3. Core-to-Edge Density & Luminance Gradient

- **Warning Signs**: Smoke, fire, or energy has uniform brightness from center to edge, or terminates with a hard plastic cutout.
- **Criteria**:
  - Fire/energy shows distinct thermal/intensity tiers (white-hot core → saturated mid-layer → soft dark outer edge / residual smoke).
  - Volume edges dissipate naturally with `density` and `age` without harsh clipping.
- **Node Direction**: Stretch `temperature`/`burn`/`density` Ramp gradients in the Shader or Volume Visualization; drive particle `Alpha` and emission with lifecycle Ramps for smooth fade-in and fade-out.

## 4. Temporal Rhythm & Physical Inertia

- **Warning Signs**: Particles or debris travel at constant linear velocity and spawn/die simultaneously, lacking explosive punch or drag.
- **Criteria**:
  - Explosive initial acceleration, mid-flight bending/trailing from air drag and turbulence, and gradual deceleration/dissipation at the tail.
  - Velocity variation and **secondary motion** (e.g., main beam pulling ambient micro-particles into vortices; primary fracture accompanied by fine debris and dust).
- **Node Direction**: Check `POP Drag`, initial `v` randomization, speed/age-weighted forces, randomized `life`, and `substeps` (preventing stepping gaps on fast emitters).

## 5. Real-World Scale Perception

- **Warning Signs**: A massive explosion rolls too fast with too little detail (looks like a tabletop lighter), or close-up energy looks like thick plastic tubing.
- **Criteria**: Velocity, vortex scale, and gravity match real-world scene units (1 unit = 1m). Large-scale phenomena move slower with denser detail; small-scale phenomena are snappier and sharper.

## 6. Cheap-CG Red Flags (Auto-Fail Critical / Moderate)

1. Static noise mapped onto a rigid cylinder/ring without genuine flow or deformation.
2. Visible stepping/beading on high-speed particles (insufficient substeps or uninterpolated source positions).
3. Blocky voxel aliasing or hard bounding-box clipping on volumes.
4. Cranking emissive brightness indiscriminately to mask weak silhouette or structure.
