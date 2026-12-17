# Glassy in raster: tuning, baking and calibration

Use [Glassy](glassy.md) and the [material board](../examples/matter/materials.png) for appearance. The optional [Python renderer](../tools/render_materials.py) uses NumPy and Pillow 10.1 or newer to bake glass from a supplied scene for slides and static figures. Its neutral presets control sampling, diffusion and displacement, not the nine finishes.

To compare materials, follow one recognizable background edge through the component. **Silver** largely hides it. **Frosted** spreads it while retaining the broad scene color. **Liquid** shifts its position near the curved rim while leaving much of the center transmissive. Lowering a rectangle's opacity does none of those jobs. A thin test line can help calibrate the effect; the finished diagram need not carry a pattern.

A useful way to think about one point on the face: sample the clean scene at a coordinate offset by the edge shape, with the chosen diffusion. Mix local detail with broad illumination, then add the body veil, inner shade, and reflected light. Draw the foreground last. Flat media can approximate those steps with registered layers; no particular shader is required.

For a rectangular pane, the **shorter side** sets rim width, shadow softness, diffusion, displacement and the default corner radius. The center-to-edge light and thickness fields follow each axis separately. Do not stretch a rendered square: the rim along the long dimension will thicken and its backdrop will no longer register. Use the chosen radius directly; there is no fixed slide-point cap.

## Layer stack, from back to front

**Essential** means the cue must survive the export, not that it needs a separate graphic object. **Restrained** means suppress it where it competes with the information. **Optional** means omit it unless it improves the result at its real size.

| Layer | Silver Glass | Frosted Glass | Liquid Glass |
|---|---|---|---|
| 1. Environment and illumination | **Essential:** establish the white page or light slide. | **Essential:** identify the backdrop and its lightest region. | **Essential:** identify the light source, bright bands and colored neighbors. |
| 2. Background sampling and transmission | **Restrained:** opaque for print; keep data out of the material. | **Essential:** transmit broad changes in hue and luminance. | **Essential:** sample the actual environment or a registered clean copy. Vary transmission across the face. |
| 3. Refraction or diffusion | **Restrained:** no displaced labels, lines or data. | **Essential:** diffuse fine detail without erasing the broad scene. | **Essential:** offset the sampled scene across a curved thickness profile; keep the interior clearer than the edge. |
| 4. Tint and surface density | **Essential:** neutral near-white body. | **Essential:** a light- or dark-adapted veil for usable contrast. | **Essential:** light density in the core, more at grazing edges; allow a little nearby color to bleed into the glass. |
| 5. Internal shading and depth | **Essential:** one smooth, shallow tonal transition. | **Restrained:** soft shading, not a second panel inside the first. | **Essential:** a soft inner shade separates the transmitting center from the thickness of the edge. |
| 6. Edge thickness and optical rims | **Essential:** slim luminous upper/lower edges and slightly darker sides, separate from the functional outline. | **Essential:** a fine, partly reflective boundary. | **Essential:** a nonuniform rim that changes around the contour with the incident light. |
| 7. Directional specular reflections | **Restrained:** no chrome stripe, molded bevel, or hot spot over a label. | **Restrained:** one broad, low-intensity reflection. | **Essential:** localized reflections; leave part of the perimeter quiet. Changing the light should move the highlight. |
| 8. Microtexture | **Optional:** normally absent, especially in print. | **Optional:** very fine grain, never a substitute for diffusion. | **Optional:** restrained, surface-bound grain. Turn it off if it flickers, bands, or dirties the icon. |
| 9. Sharp foreground | **Essential:** text, ports, axes and arrows stay editable where possible. | **Essential:** content, state and focus are outside the blurred layer. | **Essential:** composite icons and type after all displacement, shading and grain. |

## Tuning controls

The [machine-readable presets](presets.json) are starting points, not measured optical constants. The table gives working intervals. Let the final-size render override a number. Lengths are fractions of the shorter component side **s**: `0.02` is two drawing units on a 100-unit tile. Other strengths are normalized 0–1 artist controls. Native blur sliders, physical units, and color pipelines are not interchangeable.

| Preset field | Silver | Frosted | Liquid | What to tune in the output |
|---|---|---|---|---|
| `transmission` | 0–0.15 | 0.55–0.95 | 0.75–1 | Amount of local scene detail retained versus broad ambient light **before** the veil. |
| `opacity` | 0.85–1; print 1 | 0.18–0.65 | 0.03–0.35 | Coverage of the body tint, not opacity of the whole object. It is not `1 − transmission`. |
| `diffusion` | 0–0.025 s | 0.04–0.18 s | 0–0.05 s | Effective sampling-blur radius. Widen it if Frosted still shows sharp backdrop lines. |
| `refraction_strength` | 0 for print | 0–0.02 s | 0.03–0.18 s | Lateral displacement budget. Follow a line crossing the rim; do not double the whole image. |
| `material_tint` | neutral near-white | neutral veil, light or dark | weak effective scene-related bias | The sRGB swatch is mixed into the body, not painted over it. Even a deep slate swatch should contribute little: if a warm backdrop still reads blue, reduce the tint's contribution. |
| `rim_thickness` | 0.005–0.035 s | 0.005–0.035 s | 0.01–0.075 s | Width of the edge treatment, distinct from an accessibility or connector boundary. |
| `rim_luminance` | 0.15–0.60 | 0.10–0.50 | 0.15–0.90 | Reflection strength relative to the scene, not an absolute white border. |
| `internal_shading` | 0.04–0.22 | 0.03–0.22 | 0.08–0.40 | Amount of inner shade. Keep the central reading field quiet. |
| `specular_intensity` | 0.02–0.25 | 0.04–0.30 | 0.18–0.85 | Strength of localized highlights. Lower it before sacrificing a mark's contrast. |
| `light_direction` | keep the Silver rim signature | follow broad illumination | follow the scene per object or shot | Direction **toward the source**, clockwise from screen right (90° down). An explicit angle wins; otherwise read the local clean scene, falling back to the preset if it gives no reliable direction. |
| `surface_roughness` | 0.40–0.90 | 0.55–1 | 0.05–0.45 | Higher values broaden/soften reflections. Roughness is not a request to blur foreground text. |
| `microtexture_intensity` | 0–0.005 | 0–0.015 | 0–0.02 | Fine grain amplitude. Default to zero if it cannot be resolved cleanly. |
| `corner_radius` | 0.06–0.25 s | 0.10–0.32 s | 0.10–0.32 s | Match geometry across comparisons; do not try to create depth by rounding more. |
| `shadow_softness` | 0–0.07 s | 0.015–0.12 s | 0.015–0.14 s | Spread/softness of the contact shadow, not its darkness. Usually omit the cast shadow for paper. |

Tune in order: scene and silhouette → transmission and veil → diffusion **or** displacement → thickness and light → foreground contrast. If the mode is wrong, fix the optical cue first. More glow will not turn Frosted into Liquid.

## Rendering a pane without flattening its text

The optional Python renderer takes `(x, y, width, height)` in integer image pixels, not `(center_x, center_y, side)`. A square is just a box with equal sides. Supply the clean scene as an RGB array of floats from 0 to 1. If the pane sits on an opaque group panel, paint that panel into the clean scene first; do not sample a finished neighboring card or its text.

```python
layers = surface_layers(scene, (80, 50, 360, 140), 'liquid', presets['liquid'])
```

`layers.body` is the unmasked, scene-colored face at the box size. In a vector editor use it as the native rounded shape's picture fill; in a raster composite clip it once with `layers.mask`. Place `CAST_COLOR` at `layers.shadow_origin` using `layers.shadow_alpha` for opacity, **behind** the face. `surface(...)` gives the finished composite instead. Both accept `radius=` in pixels and `illuminated_from=` in degrees; omitting the angle requests scene lighting, not a fixed upper-left light.

For slides, [keep the text editable](light-slides.md#keep-the-card-editable) and [refresh the sample after a move](moving-a-pane.md). Use the [registration study](../examples/matter/finish-study.png) to compare the centre, curved lip and least-lit corner with the bare scene. Judge the [finish](glassy.md#judge-the-finish) separately. If a user supplies a target, place the original beside the actual export instead.

## Frosted Glass: measure blur against a veil

Compare the same region of the project backdrop untreated, under a veil alone and under the same veil with blur. A veil reduces contrast without spreading the edge. Browser backdrop blur samples what is behind the pane. A blurred copy must stay registered with that scene; resample it when anything moves. Draw foreground ink separately.

1. **Hold the geometry fixed.** Use the same viewport, zoom, pixel ratio and scene coordinates. A blurred pane should broaden a light–dark edge inside the outline while leaving the outside sharp.
2. **Check fine and broad features separately.** Compare the [relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance) of adjacent fine marks with the veil-only result. Blur should reduce their contrast without flattening broad regions of different color into a single opaque fill.
3. **Check foreground and fallback.** Measure the weakest local contrast under actual glyphs, not the average pane. Repeat with transparency disabled and at the smallest intended size. Verify the browser result rather than relying on support for a style property.

## Accept or repair

| Reject this result | Fix it before sign-off |
|---|---|
| Ordinary gray rectangle, chrome stripe, or molded-plastic bevel presented as Silver | Separate the real outline from a fine upper/lower gleam and slightly darker sides. Use one smooth internal field; keep connectors and labels unobstructed. |
| Sharp, merely dimmed background presented as Frosted | Diffuse an actual scene sample. Change the backdrop: color should change while fine detail softens inside the face. |
| Flat translucent card, uniform luminous border, or highlight on the unlit side presented as Liquid | Trace the sampled feature, then isolate edge displacement, thickness and the incident light. Move the light or object; the rim should not remain a fixed stencil. |
| Heavy shadow, glow or grain competing with a glyph | Reduce the offending layer, not the label. Verify foreground contrast against the actual composite, both in the brightest region and in the fallback. |
| Beautiful at 400% zoom, featureless or busy at delivery size | Inspect at native display size and the smallest intended size. Simplify the edge lighting or enlarge/reflow the component; do not shrink labels to save a layout. |

For web finishes, inspect the [browser board](../examples/matter/materials.html) and check focus and contrast in the [explorer](../examples/matter/app.html) against the [delivery checklist](validation.md#check-a-deliverable).
