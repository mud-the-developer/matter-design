# Backgrounds

The canvas is a quiet atmosphere: a base tone and a few broad pools of light and shade. It is gradient-based in every renderer, never noise or an image. Its tones are neutral gray: a tinted canvas would hide the difference between warm Polished and cool Glassy surfaces.

## Three modes

| Mode | Built from | Use it for |
|---|---|---|
| Diffuse Haze (default) | Bright base tone plus four broad, overlapping radial fields with an eased falloff | Diagrams, slides, product pages |
| Silk Gradient | Base tone plus three long fields at one angle; no folds or ribbons | Covers and hero pages |
| Clean Studio | One solid neutral, `#FAFBFB` light | Publication, print, dense interfaces, controlled material tests |

In `tools/matter_svg.py`: `FIELDS`, `atmosphere(doc)` and `Doc(background=, intensity=, dark=)`. In CSS: `data-background`, `data-theme="dark"` and `--m-intensity` on the canvas element.

## The fields

Each field is an ellipse: centre and radii as fractions of the canvas, a rotation, a tone and an opacity. Opacity falls from the centre through stops at 0, 22, 45, 68, 86 and 100% of the radius (1, .86, .56, .24, .06, 0), so no boundary shows.

- **Haze.** Four fields in three tones over the base: the highlight at the top-left corner, the depth tone at the bottom-right, and the haze tone at the top-right and bottom-left. Every centre is on an edge or corner, so the middle, where information usually sits, keeps the base tone, while the canvas still shows a quiet, perceptible change of light that glass can reveal.
- **Silk.** A long light band crosses the top and a long shade band the bottom, both tilted -14°. A thin, weak light streak runs through the middle at the same angle, so Silk is less quiet behind text.

## Tokens

| Token | Light | Dark |
|---|---|---|
| Atmospheric Highlight | `#FAFBFB` | `#333537` |
| Atmospheric Base | `#F1F2F3` | `#1F2021` |
| Atmospheric Haze | `#E6E8E9` | `#1A1B1C` |
| Atmospheric Depth | `#DADCDE` | `#121314` |
| Clean Studio | `#FAFBFB` | `#1F2021` |

Material faces stay light in both themes, so ink on a surface is always `#17191C`. Only text, connectors and plates that sit directly on the canvas follow the theme; their values are in [palettes](palettes.md).

**Intensity** (0 to 1) multiplies every field's opacity. It is separate from the theme (luminance), the lighting of the materials and the materials themselves.

## Information comes first

- Keep luminance stable behind text, charts and controls. Put variation at the edges, in empty space and around objects.
- Measure contrast on the composite at the least favorable point. If a field lowers it, move the content, put an opaque plate under it, or lower the intensity.
- Frosted and Liquid Glass sample the atmosphere, because it is drawn inside the clean `#scene` group. Frosted shows it as a soft shift of tone. A smooth field gives Liquid Glass nothing to bend, so add a local trace under it. Silver Glass and the opaque families ignore it.

## Build it

| Renderer | Construction |
|---|---|
| SVG | A base `rect`, then one full-size `rect` per field filled with a `radialGradient` (`gradientUnits="userSpaceOnUse"`, `cx="0" cy="0" r="1"`, `gradientTransform="translate(cx cy) rotate(a) scale(rx ry)"`) carrying the six eased stops as `stop-opacity`. No filter. |
| HTML and CSS | Layered `radial-gradient(rx ry at cx cy, ...)` over the base color, one per field, transparent at 100%. CSS cannot rotate them; drop the angle. Silk is one `linear-gradient(166deg, ...)` instead, without the middle streak. `assets/matter.css` scales the tones by `--m-intensity` with `color-mix()`. |
| Canvas | Per field: `translate`, `rotate` and `scale(rx, ry)`, then `createRadialGradient(0, 0, 0, 0, 0, 1)` with the eased stops, and `fillRect(-1, -1, 2, 2)`. |
| WebGL | In the fragment shader, start from the base color and, per field, mix toward its tone by `opacity × (1 − smoothstep(0, 1, d))`, where `d` is the distance in the field's rotated, scaled frame. That curve matches the stops. No noise. |
| Figma, PPTX | One full-bleed rectangle per field with a radial gradient fill from the tone to fully transparent, locked behind the content. Each stays editable. PPTX may lose the rotation. |
| Image model | Ask for "soft diffuse light gray studio backdrop, broad smooth luminance falloff, quiet center, seamless". Exclude grain, noise, texture, dust, smoke, fog, clouds, bokeh, vignette, light rays, waves, ribbons and color casts. Generate it alone; add content in an editor. |

**Fallbacks.** Without gradients, fill the base tone flat (`#F1F2F3` light, `#1F2021` dark). For print and publication, use Clean Studio. The stylesheet drops the fields under `prefers-contrast: more`, uses system colors under `forced-colors` and prints on white.

## Banding

Without grain, a slow gradient can show 8-bit steps, most often on a large dark canvas. Fix it with lower intensity or a larger field. Do not add noise or dither.

## Reject

- Grainy, cloudy or dirty: noise, dust, smoke or fog.
- Dramatic: a strong vignette, a hard diagonal, a bright spot behind content.
- Monotonous: repeating gradients, waves, ribbons or stripes.
- Banded, or with a visible field boundary.
