# Matte

**Porcelain white.** Light scatters at the surface: no mirror image, no view through. Form reads from soft shade alone, so a matte face is safe under text and next to data. Matte is bright, clean and neutral; it never reads as gray paper, dull metal or a dirty surface.

![Material board: the Matte column shows Soft Clay, Matte Ceramic and Satin Metal.](../examples/matter/materials.png)

## Color

White highlight `#FFFFFF`, body `#F7F7F5`, shading `#E0E2E3`, occlusion `#A9AEB3`. The color sits across the whole body: a trace of warmth in the lit face, a trace of cool in the shade. Shade and occlusion stay light; a dark edge on a matte face reads as an outline. See [palettes](palettes.md#material-color).

## The three presets

Lengths are fractions of the shorter side **s**. Exact stops are the recipes in `tools/matter_svg.py` and `assets/matter.css`.

| Property | Soft Clay | Matte Ceramic | Satin Metal |
|---|---|---|---|
| Body | Neutral white that falls gently to light shade toward the lower right | Dense white under one broad pool of light from the upper left; shaded regions stay luminous | White anodised metal: one broad, low-contrast directional sweep. It must still read as metal with the brushing hidden. |
| Roughness | Highest; no highlight with an edge anywhere | High; one broad light, no sheen, no grain | Medium and anisotropic: the band is the only reflection, tighter than ceramic's falloff, with no hot spot |
| Edge | No chamfer. The wide, soft light and shade follow opposite sides of the silhouette. | A short, cool turn on the far side. A fine chamfer catches light at the near corner and fades along the sides. No bright inner rim: that reads as glass. | A machined inset rim, white at the top to gray at the bottom |
| Texture | None | None | Short, faint directional marks, not end-to-end scratches. Omit vector brushing when the shorter side is under 48 px. |
| Study geometry | Soft and round: radius 0.34 s | Dense slab with a precise edge: radius 0.20 s | Precise plate: radius 0.14 s |
| Contour | A light gray hairline | A light gray hairline, never a dark outline | A gray hairline |
| Shallow Relief adds | A soft cast shadow and a broad diffuse roll | A short cast shadow and far-edge occlusion | A short cast shadow and a narrow machined bevel |
| Planar keeps | Body gradient, hairline, a faint contact shadow | The same, plus the pool of light and the chamfer line | The same, plus band, directional sweep and brushing |

Clay rolls off slowly and has no crisp edge; ceramic has a tighter edge turn and a fine lit chamfer. Satin Metal has a broad directional reflection without the warmth or sharp horizon of Polished metal. The model is [directional microscopic roughness](https://pbr-book.org/4ed/Reflection_Models/Roughness_Using_Microfacet_Theory): show its effect on reflected light before drawing surface marks.

Compare the left column of the [curved study](../examples/matter/links-study.png) on both sides of the crossing. Clay carries shade further onto the face than ceramic. On satin, the lay turns with the part. Follow the circumference on a ring and the machining direction on a plate. A patch of concentric marks at a bend means the grain follows the screen instead of the surface.

## When each one earns its place

- **Matte Ceramic** is the body of most things: device housings, panels that hold controls, objects in a diagram. On a white page it needs its hairline and contact shadow, or it disappears.
- **Soft Clay** is the soft, touchable one: a large button, a friendly focal object. Use it on few shapes.
- **Satin Metal** says "this is a machined part": a chassis, a sensor plate, a secondary control. It carries an icon; keep small text beside it.

A project color may replace the face of ceramic or clay (`tint=`, keep the edge and shadow). Do not color Satin Metal.

## Build it

| Renderer | Construction | Falls back to |
|---|---|---|
| SVG | Use `surface(doc, 'matte-ceramic', Shape(x, y, w, h, r=radius), relief='planar')` on a face of the project drawing. Ceramic has a body gradient, a light pool and chamfer; clay has a broader edge turn. Satin adds a directional sweep, a rim and `Directional Brushing`: two compound vector paths with varied horizontal strokes. Draw text after the material. | Without blur, keep the body, rim and hairline. Without brushing, Satin keeps its broad band. |
| HTML and CSS | `class="m m-matte-ceramic"` (or another preset). `--m-d` scales depth, `--m-r` the radius, `data-relief="planar"` removes cast shadow and curvature shade. | Print: white face, fine border, no shadow. Forced colors: system colors and a visible border. |
| Canvas, WebGL | Canvas: gradient fill, clipped inner strokes, `shadowBlur` for the cast. Shader: a Lambert term from a rounded-box normal; for satin add an anisotropic highlight stretched along x. | Gradient fill plus hairline. |
| Figma, vector tools | Use the [native builder](figma.md). `Grain Light` and `Grain Shade` are separately editable inside `Directional Brushing`. On the [material board](../examples/matter/materials.png), hide that group at 100%: the sweep should survive. At one-third size the individual marks should disappear. Clay and ceramic have no grain. | Below 48 px, omit vector brushing rather than scaling down a textured large swatch. |
| PPTX | Native rounded rectangle, gradient fill with the palette tones, hairline outline, optional soft outer shadow; text stays in the shape. Brushing needs a picture fill; without it Satin Metal is a banded gradient. | Solid body fill and a hairline outline. |
| Image model | "matte white porcelain [object], dense body, soft diffuse light from the upper left, very soft shading, no reflections, neutral light gray background" (or "soft white clay", "white anodised aluminium, faint horizontal brushing"). Ask for no lettering; add type in an editor. | Not applicable: regenerate. |

At tint strength 0 the body and shade become equal-luminance grays; nothing else changes.

## Reject

- A gray face, a dark shade or a dark outline. Matte is white.
- A hard-edged highlight on clay or ceramic. That is enamel.
- White on white with no hairline or contact shadow.
- Puffy, inflated clay, or Soft Clay on every object.
- Grain added "for realism" to ceramic or clay. It bands in export and dirties the page.
- Satin Metal with a warm tone or a crisp specular line. That is Polished.
