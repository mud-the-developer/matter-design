# Glassy

**Ice blue.** Glass is defined by what it does to the scene behind it. Follow one background feature through the surface: **Silver Glass** hides it, **Frosted Glass** diffuses it, **Liquid Glass** bends it at the rim. Lowering a rectangle's opacity does none of these, and a blue fill is not glass.

![Material board: the Glassy column shows Silver Glass, Frosted Glass and Liquid Glass over the same trace.](../examples/matter/materials.png)

## Color

Highlight `#F9FCFF`, transmitted `#E5EFF7`, edge `#B6CEDF`, deep edge `#8EA9BD`, rim line `#5F7C91`. The centre stays near neutral and, where it transmits, translucent. The ice blue gathers where glass is optically thick: lateral edges, the lip, inner contours and internal shade. See [palettes](palettes.md#material-color).

## The family signature

All three share it, and it is what separates glass from a pale card:

- **Cool lateral density**, darker than the face on Silver and Frosted; on Liquid, concentrate it in the curved lip.
- **Directional reflections.** Silver and Frosted can carry bright upper and lower rims. On clear Liquid Glass most of the perimeter can disappear; never brighten the whole outline to make the pane visible.
- **A near-neutral centre** that never competes with what is on or behind it.
- **Optical depth from thickness**, not from a drop shadow.

## The three presets

Lengths are fractions of the shorter side **s**. Exact stops are the recipes in `tools/matter_svg.py` and `assets/matter.css`.

| Property | Silver Glass | Frosted Glass | Liquid Glass |
|---|---|---|---|
| Transmission | None: a back-silvered pane. Safe over anything. | Broad color and light pass and a shape stays legible; fine detail does not. Drawn as a blurred, clipped copy of the clean scene (0.024 s, at least 2 px) under a milky veil. | The centre transmits the clean scene in place. A mark crossing a straight side at a right angle stays straight; an oblique mark can bend at a curved lip and returns to register inside. |
| Face | One pale silver gradient, shallow enough for primary ink at 7:1 | The veil: white at the top to a trace of ice at the bottom, whitest toward the light | Clear when a backdrop is available. No wash, blur or grain across the centre. |
| Lateral edges | The signature: cool density about 0.1 s wide on each side, fullest at mid height and gone at the corners, lighter on the lit side; plus a rim band that is dark and cool along the sides (32 to 70% of the height) | A denser lip (0.045 s), lit toward the light and ice blue away from it; the outer rim is cool at mid-height | A rounded lip (about 0.09 s), with an interrupted glint toward the light and a focused line of light, the caustic, on the far inner edge. Short polishing marks follow supported turns at 56 px and above; omit them on custom outlines. |
| Upper and lower rims | The rim band turns white above, brightest at the lit corner, with a quieter reflex below and a crisp white line just inside | White | A short lit glint and a quieter return opposite; no continuous white band |
| Outline | One functional outline in the rim-line color, the same in every contrast mode | A thin cool contour | A thin cool contour; no nested outlines |
| Study geometry | Flat pane: radius 0.18 s | Flat sheet with a soft edge: radius 0.22 s | Thick slab: radius 0.26 s |
| Shallow Relief adds | Subtle inner shade, never a cast shadow | A faint ambient shadow and inner shade | A soft cast shadow |
| Planar keeps | Silvered sides, face and rim | Diffusion, veil, lip, rims | Clear face, lip and local glints; refraction at 48 px and above on supported lenses, not custom outlines |

## Silver Glass, the signature

Silver Glass is the look this skill began with and the default whenever a request arrives under the old `glass-design` name.

- Cool, darker lateral rims; bright upper and lower rims.
- One controlled face gradient; ink reaches 7:1 everywhere on it.
- Parents stay restrained: a quiet Secondary Surface plate with a hairline and no rim of its own. Only the blocks inside carry the signature.
- No chrome stripe, molded bevel, glow or cast shadow.
- Connectors meet the functional outline, not the rim.

In the [material explorer](../examples/matter/app.html), select Silver Glass, then Frosted Glass. On the right link, watch the blue lines disappear behind Silver and diffuse through Frosted.

## Transmission needs a scene

- Frosted and Liquid Glass need detail **under that face**: a change of light, a colored neighbor, a trace, a ray. Over a blank page they are a pale box; use Silver Glass or Matte Ceramic there.
- Sample the **clean** scene: atmosphere, backdrop shapes and the visible opaque portions of parts behind the glass. Never include labels, states, foreground reflections or the glass itself. For an [editable example](../examples/matter/studio.svg), the silver hoop is clean gradient geometry. For a crossing that changes order, resolve [which part is visible](interlocking-links.md) before sampling.
- Give Liquid Glass a purposeful oblique crossing, not a grid of ornamental scratches. When rays enter square to a lens side, keep their levels and order. A visible kink in every beam would misstate the diagram.
- Text, icons, state and focus rings sit above the effect and are never blurred or displaced.
- A ray or trace seen through glass is scenery. A connector that carries a relationship is drawn above the glass, as plain ink.

Compare the [bare and covered fields](../examples/matter/finish-study.png) at the same scale. Check the horizontal stroke, the upper-left oblique stroke, and a patch of each ground in the clear centre. If both ends of the horizontal stroke lift the same way, the sample was shifted rather than refracted locally. If the whole rim shines on the dark ground, shorten the reflection rather than darkening the face. The direction rule follows the [local surface normal in specular transmission](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission); the editable artwork is an approximation, not a ray trace.

Inspect [Across the rim](../examples/matter/studio.png) at full size. Follow both the thin reflection on the hoop and the blue rules. If the reflection steps, use smaller changes in displacement. Ease the bend in and out so the returning image does not bunch up. Do not blur the face. Pale rings across a dark background mean the paints were clipped separately. Combine each sample before clipping it, then soften the assembled shoulder inside a hollow mask.

For vector glass, pass the width of the fine ruling to `surface(..., trace_width=...)` in drawing units. The usual 3 px setting protects narrow strokes. The 8 px rules in `studio` allow a softer transition where the reflection crosses the lens. Never increase this just because the lens is larger: the white halo of a thin dark line can close over it.

At 28 px on a dark ground the short glint may be the strongest cue. If the pane is an interactive control, give it a separate functional boundary and focus indicator; do not turn the whole material rim white. In the stylesheet, the opaque or reduced-transparency fallback replaces the transmitting edge with the same solid boundary used for flat controls.

### Check a layered SVG

Move a nonessential background mark across the same pane, then hide it. The view through the centre must follow it; the glint must stay on the glass. Inspect the edge at both positions. Reject a reflection that contains an old copy of the mark. Use a test ruling, never a data line, to check distortion.

The [Nano Banana 3 demonstration](https://deepmind.google/models/nano-banana/nano-banana-3/#vector-graphics) shows this separation. Its [layered SVG output](https://docs.cloud.google.com/gemini/platform/models/capabilities/svg-layering) can contain embedded pixel images. Inspect the actual file, not the preview. Check which layers are paths, live text, images or effects specific to one viewer. Do not send an external SVG to the Matter compiler. Rebuild approved geometry and light in the target, or identify any baked layers. Recheck after moving the backdrop; a Figma sample is a snapshot.

## Judge the finish

Compare [Through glass](../examples/matter/glass-registration.png) at the same apparent size. Trace the thin blue stroke across the upper lip, then the pair of silver lines around both corners. The lines should bend together and return to a clear, undistorted centre. Compare the brighter top edge with the quieter return below. Do not copy the drawing. The [registration study](../examples/matter/finish-study.png) checks where the background moves, not how smooth the bend looks.

- **Thickness:** follow the broad cool shade into a fine glint on the lit turn. The opposite return is quieter. Sections of the edge can disappear. A fuzzy blue frame is not glass.
- **Transition:** follow an oblique mark from outside to inside. On a supported lens it turns smoothly through the lip and settles back into the clear centre. A sharp jog, broken line or double image fails even when the direction is correct.
- **Restraint:** hide the test marks and labels. The light should still describe the form without a diagram of how it works. At small sizes keep the identifying reflection, not a miniature stack of halos.

Keep a custom outline and its holes exactly as supplied. Its backdrop stays aligned; that limitation is not a reason to invent a rounded lens. If the contour reads as a frame, revise the light on the actual form or report the finish as unresolved. Never substitute an experiment for a finished surface.

## Build it

| Renderer | Construction | Falls back to |
|---|---|---|
| SVG | Give `surface(doc, preset, shape, backdrop=id)` a clean scene. Frosted blurs a clipped copy. Liquid keeps one aligned copy; hollow bands sample the scene along the local normal of a rounded box. On organic and sloped faces the displacement interpolates between sampled contour normals. | A custom `outline` and small faces keep the backdrop aligned. Without `backdrop`, Frosted and Liquid are opaque. |
| HTML and CSS | `m-silver-glass` uses a gradient border and two lateral fields. `m-frosted-glass` scales backdrop blur with `--m-d` unless `--m-blur` is set. `m-liquid-glass` has a clear face, a cool edge and localized reflections in a masked rim. CSS does **not** displace the actual backdrop. | Opaque face under `prefers-reduced-transparency`, `prefers-contrast: more`, `forced-colors`, `data-matter-effects="opaque"`, or no filter support. |
| Canvas, WebGL | Draw the scene to an offscreen texture. Frosted samples a blurred level. Liquid reads `position + normal × offset(thickness)` from the clean texture, with the normal from the rounded-box distance field; tint by thickness toward the edge color. Composite glyphs last, unwarped. | Read from the clean background, never from a frame that already contains the object. |
| Figma | Use the [native layer workflow](figma.md). `Clear Face` transmits the aligned background; the `Refracted Lip` groups have hollow vector masks. `Lip Striae` and `Inner Caustic` can be selected separately. Silver is an opaque layered face; Frosted uses a blurred clean sample. | The editor can move these vectors, but their backdrop is a snapshot. Rebuild after moving the pane or changing the scene. |
| PPTX | Silver: native rounded rectangle with gradient fill and line; text stays in the shape. Frosted or Liquid: bake the face with `tools/render_materials.py` and use it as the shape's picture fill; see [raster tuning and baking](glassy-raster.md) and [moving a pane](moving-a-pane.md). | A baked face is not live. Silver Glass or Matte Ceramic if rebaking is not acceptable. |
| Image model | "clear glass tile with a thick rounded rim, faint ice-blue edges, near-colorless centre, the line behind it bends at the edge, soft daylight, neutral gray scene, no rainbow dispersion, no color fringe". Ask for no lettering. | Not applicable: regenerate. |

At tint strength 0 the ice tones become equal-luminance grays. The optional raster renderer uses its own neutral presets; use the [material board](../examples/matter/materials.png) for the family colors.

## Reject

- A uniformly blue translucent card, a blue-gray plastic look, or a blue outline with nothing else.
- A gray rectangle, chrome stripe, molded bevel or cast shadow presented as Silver Glass.
- A sharp, merely dimmed background, or an opaque white tile, presented as Frosted Glass.
- A flat translucent card, a uniform luminous border or a highlight on the unlit side presented as Liquid Glass.
- Prism, iridescent, rainbow or chromatic fringes at the rim.
- Shadow, glow or grain that competes with a glyph. Reduce the layer, not the label.
