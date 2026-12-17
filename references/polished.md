# Polished

**Champagne silver.** A polished surface shows its surroundings: here, one painted studio with a large soft light above and a pale floor below. The metal is predominantly bright silver; where the light falls off toward a specular edge it turns pale champagne. Shade stays neutral. Use Polished for the object the audience should look at or the part a hand moves, never for the surface they read from.

![Material board: the Polished column shows Soft Polished Metal, Liquid Chrome and Glossy Enamel.](../examples/matter/materials.png)

## Color

Highlight `#FFFCF4`, warm reflection `#EDE3CF`, neutral reflection `#C4C6C8`, shadow `#A8AAAE`. The champagne sits in the lit midtones and the lit rim, and in enamel's bounce. The base metal, the shade under the specular edge, the floor bounce of the metals and the contour are neutral. It is never a uniform warm fill, and never beige, yellow or gold. See [palettes](palettes.md#material-color).

## The three presets

Lengths are fractions of the shorter side **s**. No preset traces rays: the environment is painted. Exact stops are the recipes in `tools/matter_svg.py` and `assets/matter.css`.

| Property | Soft Polished Metal (standard) | Liquid Chrome (expressive) | Glossy Enamel |
|---|---|---|---|
| Body | Neutral silver shade that lifts toward the bottom | Light neutral silver under flowing reflections | Calm neutral white lacquer that shades slightly toward the bottom |
| Reflection | The softbox fades from silver through white into a narrow champagne falloff. The horizon curves down at the shoulders. Neutral shade below it lifts into a pale floor reflection. | A broad light meets the reflection of a dark studio panel. Their shared edge turns twice. The panel narrows in the middle, opens up the side and fades into reflected floor light. | A compact highlight shaped by the lit corner, a thin lit top edge and a champagne bounce that hugs the lower contour. The rest is body. |
| Crisp accents | Two: a specular line on the middle part of the horizon, fading at both ends, and a glint on the lit corner turn | A thin crest on the fold and a short upper glint. A quieter glint on the lower turn at larger sizes. | The highlight and the lit top edge |
| Contrast | The deepest silver sits just below the highlight. No black band, no repeated stripe. | A local charcoal return, deeper than soft silver but lighter and narrower than a mirror's dark sweep. Keep most of the face bright. | Low |
| Edge | A rim that is bright on the lit corner, nearly gone along the sides, with a faint warm reflex on the far corner; a neutral gray contour | Upper light and lower floor bounce taper in different places. Do not encircle the face with white. | Faint shade on the far edges, a faint reflex on the far corner; a gray contour. No glow. |
| Study geometry | A still, gently convex plate: radius 0.22 s | Organic drop on the material board only | Smooth button or shell: radius 0.24 s |
| Shallow Relief adds | A soft cast shadow and a faint far-edge shade | A cast shadow pooled under the form | A soft cast shadow and far-edge shade |
| Planar keeps | The whole reflection, rim, contour and a contact shadow | The same | Highlight, bounce, lit edge, contour |

On the [current board](../examples/matter/materials.png), read down the Polished column. The silver horizon bows gently, chrome changes direction and enamel has no horizon. At 28 px the lit side of silver should still be warm and the shaded side neutral.

## Reading Liquid Chrome

Follow the middle link in the second row on [light](../examples/matter/links-study.png) and [dark paper](../examples/matter/links-study-dark.png). The dark reflection narrows below the warm light, then curls up the side. Its two edges follow different curves. The lit and shaded fields meet on **one** curve so no strip of background shows between them. On a planar part the lower glint dies away before the side. Below 48 px in the vector recipe, keep the main fold and omit the secondary side and floor turns.

Keep an authored contour. On a tilted plate, follow the join between the reflective face and the turned edge all the way around. A drop overlapping that edge is a geometry error. On an asymmetric part, steer the reflected panel along the whole contour, not just the widest point. Keep the narrow waist separate from the floor glint.

Look at [Alessi BLIP](https://alessi.com/products/blip-spoon-rest) for how a dark panel narrows on a polished bend and [Chestnut](https://alessi.com/products/chestnut-pill-box) for a tapered reflection on a convex surface. In [Tom Dixon's unlit Melt pendant](https://www.tomdixon.net/lighting/ceiling/melt-medium-pendant-silver-polished-polycarbonate-mes03ch-peum2), the light folds back on itself. [Francesca Forzoni's illustrated study](https://www.creativebloq.com/3d/how-create-realistic-liquid-metal-effect-71621295) shows how short glints describe a rounded lip. Borrow those cues, not the objects, near-black fields or repeated distortions.

**Mirror Chrome** (`mirror-chrome`, `m-mirror-chrome`) remains available as an opt-in, high-contrast variant with a near-black sweep. It is not one of the nine presets: use it only when the brief asks for a dramatic mirror.

## Rules that keep it clean

- **No type on reflective metal.** Put the label beside the object. Enamel may carry a label; check contrast on the finished render.
- **One light.** Every polished object in a scene shares the same light position.
- **Calm.** One light, one horizon, one shade, and transitions that follow the form. A division that ignores the shape (an arbitrary diagonal), stacked borders, a bevel band or repeated stripes make it noisy; near-black bands make it heavy.
- **Sparing.** One or a few polished objects per page. Liquid Chrome: one, as a hero or brand mark.
- **Neutral shade.** If a shaded region reads brown or beige, the warmth is in the wrong layer.

## When each one earns its place

- **Soft Polished Metal** is the standard metal when a precise, restrained reflection helps separate a working part from its surroundings.
- **Glossy Enamel** is the polished surface that carries a label or a color: keys, buttons, product shells.
- **Liquid Chrome** is the expressive one: a hero object or brand mark, with space around it. Keep the technical silhouette. Land connectors on real terminals, not on an empty corner of the bounding box.

## Build it

| Renderer | Construction | Falls back to |
|---|---|---|
| SVG | `surface(doc, 'soft-polished-metal', Shape(...))`: clip the floor bounce and warm field to the base, then add the horizon and glint as gradient strokes. For Liquid Chrome, share the curved edge of the bright and dark panels, then cut the side and floor reflections from the silhouette. Only ask for `Shape(..., blob=.16, seed=n)` when the subject is organic. Enamel: body gradient, edge shade and light, one highlight cut from the outline, bounce. | Without blur filters Liquid Chrome loses its soft turns: use Soft Polished Metal or enamel. |
| HTML and CSS | `m-soft-polished-metal` uses the upper arc of a radial gradient for the horizon. `m-liquid-chrome` overlays a neutral vector fold and floor on a tintable light. These are backgrounds, not masks on the control. `m-glossy-enamel` draws its highlight in `::before`; use `--m-tint` for body color. | The web fold stretches with the box. For extreme aspect ratios or a custom outline, use the fitted SVG. `forced-colors`: border only. |
| Canvas, WebGL | Canvas: the same gradients and clipped paths. Shader: sample a small painted environment strip (warm light, specular edge, neutral shade, floor) by the reflected normal; a matcap texture does the same job. | Static gradients as above. |
| Figma, vector tools | Put the reflection inside the silhouette mask. For Liquid Chrome, edit the shared curve of `Reflected Softbox`, `Reflection Fold` and `Specular Fold` together. Edit the opposite edge of `Reflection Fold` independently to control its width. | Enamel: two fills, no effects. |
| PPTX | Enamel: gradient fill plus one small semi-transparent white shape for the highlight; text stays native. Soft Polished Metal: one gradient fill (light field, horizon, shade, floor) plus a white line. Liquid Chrome needs blur: place it as an SVG or picture and keep its label as a native text box. | Enamel, or Satin Metal from the matte family. |
| Image model | "softly polished silver metal [object], calm neutral studio, one large softbox above, bright silver with a pale champagne tone where the light falls off, one crisp highlight edge, light neutral gray shading, no black bands, no gold, no iridescence, neutral light gray seamless background". Ask for no lettering. | Not applicable: regenerate. |

At tint strength 0 the champagne tones become equal-luminance grays: the reflection keeps its shape and the metal reads as plain silver.

## Reject

- Near-black bands, or a flat gray gradient with a white stripe.
- A uniform beige, yellow or gold cast; shaded regions that read brown; a muddy gray face.
- Warmth that only appears at large size.
- Stacked borders, a bevel band, an inset screen or repeated stripes.
- Reflections in more than one hue, or a colored glow around the edge.
- A label, icon or data mark drawn straight on a reflective metal face.
- Several polished objects with highlights on different sides.
- Gloss on a chart, a table or a long text panel.
