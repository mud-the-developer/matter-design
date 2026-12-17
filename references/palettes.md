# Palettes

Three kinds of color, decided separately: the neutral base (canvas and ink), the material color of each family, and accents that carry meaning. A project palette or brand color always wins over the tokens below.

## Material color

Each family has a color identity that belongs to the material itself. It is distributed the way that material holds color, never laid over the whole surface.

| Family | Identity | Highlight | Body or lit tone | Shade or edge | Shadow or rim reference |
|---|---|---|---|---|---|
| Matte | Porcelain white | `#FFFFFF` | body `#F7F7F5` | shading `#E0E2E3` | occlusion `#A9AEB3` |
| Polished | Champagne silver | `#FFFCF4` | warm reflection `#EDE3CF` | neutral reflection `#C4C6C8` | shadow `#A8AAAE` |
| Glassy | Ice blue | `#F9FCFF` | transmitted `#E5EFF7` | edge `#B6CEDF` | deep edge `#8EA9BD`, rim line `#5F7C91` |

Where the color sits:

- **Matte**: across the whole diffuse body. Bright white with a trace of warmth in the body and a trace of cool in the shade, so it reads as porcelain rather than gray paper. Occlusion stays light.
- **Polished**: in the lit midtones, where the large light falls off toward a specular edge, and in the lit rim and enamel's bounce. The base metal and every shaded region stay neutral silver. Never beige, yellow or gold; never a warm overlay.
- **Glassy**: in the lateral edges, the lip, inner contours and wherever the glass is thick. The centre stays near neutral and, where it transmits, translucent. Never a blue fill.

Controls:

- **Strength.** One setting from 0 to 1, default 1: `Doc(tint_strength=)`, `--tint-strength` on the command line, `--m-tint-strength` in CSS (on any subtree). It moves every material color toward the gray of the same luminance, so form and contrast do not change.
- **Monochrome fallback.** Strength 0 gives pure neutral grays. Use it for scientific publication, print and any brand palette the material color would compete with. Print and `forced-colors` styles drop materials altogether.
- **Not an accent.** Material color carries no meaning. Project color mappings, data encodings and interaction states keep their own colors, and a caller's body color (`tint=`, `--m-tint`) is never shifted.
- **Grayscale.** Look for changes of light, not hue: diffuse shade, a crisp reflection, or the darker sides of a silvered pane. Frosted softens a background line; Liquid transmits it sharply, with a local bend only when size, crossing angle and renderer allow it. These are visual cues, not a code for data or state.

The palette lives in `PALETTE` in `tools/matter_svg.py` and as `--m-porcelain…`, `--m-champagne…`, `--m-silver…` and `--m-ice…` in `assets/matter.css`.

## Neutral base

The canvas is a background mode with its own construction, intensity and dark theme: [backgrounds](backgrounds.md). It is neutral on purpose: a tinted canvas would hide the difference between the warm and the cool family. Material faces stay light in both themes, so ink on a surface is always Primary Ink; only text, connectors and plates that sit directly on the canvas take the dark values. Shadows, highlights and transparency change the color beside a mark: check the export, not just this table.

| Token | Light | Dark canvas | Use |
|---|---|---|---|
| Atmospheric Highlight | `#FAFBFB` | `#333537` | Light fields; the Clean Studio canvas in light |
| Atmospheric Base | `#F1F2F3` | `#1F2021` | Base tone of the canvas; Clean Studio in dark |
| Atmospheric Haze | `#E6E8E9` | `#1A1B1C` | Mid fields between light and shade |
| Atmospheric Depth | `#DADCDE` | `#121314` | Shade fields |
| Primary Surface | `#FFFFFF` | unchanged | Chart, text plate, foremost face |
| Secondary Surface | `#F3F4F6` | `#2A2E34` | Parent, quiet group or inset |
| Material Depth | `#C3C8CF` | `#4A515A` | Parent hairline, contact tone, nonfunctional separators |
| Structural Edge | `#707780` | unchanged | Functional silhouette, not a glint |
| Secondary Ink | `#454A52` | `#B9BFC7` | Units, descriptions, secondary labels |
| Primary Ink | `#17191C` | `#F3F4F6` | Headings, values, primary labels |

**Contrast modes.** Balanced is the default; Soft for expressive compositions; Sharp for scientific diagrams and dense interfaces. A mode tunes connector weight, Flat and chart frames, parent hairlines and contact-shadow crispness. It never wraps a material in a thick dark outline, never softens essential ink, and does not change material, geometry, type size or data.

## Accents

Use an accent only where it means something: the focal value, one category, a state. One accent is normal; two when the content has two kinds of thing. Encode the same meaning a second way (shape, dash, label), because color fails in grayscale and for many readers.

The ten pairs sit at OKLCH lightness 0.80, so the two fills weigh the same on a light ground and both take dark ink. Do not shift a supplied palette to match that lightness.

| # | Primary (circle, solid line) | Secondary (diamond, dashed line) |
|---|---|---|
| 01 | Blue `#80C5FF` | Amber `#EAB532` |
| 02 | Cyan `#37D2F2` | Coral `#FFA383` |
| 03 | Lavender `#C9ACFF` | Lime `#BBC93C` |
| 04 | Violet `#B6B4FF` | Mint `#6AD895` |
| 05 | Sky `#60CCFC` | Apricot `#FBA952` |
| 06 | Orchid `#E8A0EC` | Gold `#DCBC33` |
| 07 | Periwinkle `#A4BBFF` | Seafoam `#49D9B9` |
| 08 | Aqua `#43D5DC` | Rose `#FDA1A0` |
| 09 | Mauve `#D3AAF3` | Chartreuse `#A0D06B` |
| 10 | Powder Blue `#97C1F7` | Peach `#F2AB83` |

- Reuse the accent a project already approved. If a new accent matters and none exists, ask once; otherwise take pair 01, which the examples use.
- An accent fill needs a darker outline or mark of the same hue for 3:1 against the surface (`#1C4B70` with Blue).
- Text is ink, not accent.
- Next to Glassy surfaces, a blue accent needs its outline and its second encoding to stay distinct from the ice-blue material; pick another pair if the two would be read as one.

## Project colors on materials

- **Matte**: Ceramic and Clay take a project color as the face color; keep it light enough for dark ink, or switch the ink to white and check contrast.
- **Polished**: only Glossy Enamel takes a body color. Metal keeps its own.
- **Glassy**: Frosted and Liquid Glass show the color behind them; that is the scene, not a new accent. An accent control under clear glass keeps its meaning.
- Excluded everywhere: prism, iridescent, holographic and rainbow effects, neon glows, and chromatic fringes at glass edges.
