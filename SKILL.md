---
name: matter-design
description: Design or restyle scientific figures, architecture diagrams, charts, slides, interfaces, dashboards, hardware visuals, icons and brand artwork. Build editable Figma Design or Figma Slides artwork, directly or through Muse. Choose Matte, Polished, Glassy or Flat surfaces by role. Not for prose or code-only changes.
---

# Matter Design

**Matte. Polished. Glassy.**

Distinct Materials. Minimal Forms. Sharp Information.

A material design system: three material families, each with its own color and its own way of handling light, on simple modern geometry. It is not a 2.5D illustration style, a skeuomorphic UI kit or a set of decorated rounded rectangles.

Follow the requested style, language and format. Preserve interface actions, labels and states; in figures, preserve values, units, groups, arrow directions and reading order. **The brief supplies the subject. Matter supplies the material, not the illustration.** Reuse a drawing only when the user requests it or it is the approved original for this subject in this project. A bundled example is neither approval nor evidence.

## Principles

1. **Material identity.** Each family is recognizable without a label, by color and by surface behavior.
2. **Minimal geometry.** Circles, capsules, thin plates, clean silhouettes. Depth only where it informs.
3. **Specific form.** A silhouette and its working parts should explain this subject, not just name its category.
4. **Information clarity.** Text, data, icons and connectors stay flat, sharp and above every effect.
5. **Purposeful material.** A surface gets a material when the material says something. The rest stays Flat.
6. **Detail follows the form.** Once the outline works, compare how light turns on the [curved studies](examples/matter/links-study.png) or falls away on [small controls](examples/matter/materials.png). Transfer that behavior, never the example's subject, layout or decoration.

## Workflow

1. **Understand** what the reader must see first. Check the brief, supplied originals and this project's approved figures and `design/PROFILE.md` when present. If text suffices and no visual was asked for, write a sentence or a plain table.
2. **Establish the form before looking at style examples.** For a physical subject inspect its construction. For an operation show what changes, not imaginary hardware. When the form is open, [compare two flat studies](references/composition.md#design-the-form). Which visible feature would change if one fact in the brief changed? Preserve supplied geometry on a restyle.
3. **Lay out** grouping, reading order and connectors. For an unsettled diagram compare two genuinely different arrangements with the same information. Choose Planar, Shallow Relief or Spatial only after the information reads Flat.
4. **Choose materials** by role. Decide what the composition is: matte-dominant, polished-dominant, glassy-dominant or hybrid.
5. **Build** in the target's native, editable primitives. Set one upper-left light. Shape the broad response first, then the edge turn, the contact with the next part and finally any fine detail. For Figma, use the [Figma workflow](#build-in-figma).
6. **Review the finish separately from function.** Inspect the export at delivery size, one third and the smallest intended size. Cover names on the [material board](examples/matter/materials.png). If two finishes differ only in hue, correct their response to light. Never sharpen all the edges together. For Liquid Glass [follow an oblique mark](examples/matter/glass-registration.png) through the lit rim and back into the clear face. A correct path or editable file can still [fail the visual review](references/validation.md#material-review).

Ask only when a wrong guess would change the deliverable; otherwise choose, proceed and state the choice.

## Materials

| Family | Identity | Light does this | Presets | Typical roles |
|---|---|---|---|---|
| **Matte** | Porcelain white | Soft Clay rolls off slowly. Matte Ceramic turns quickly at a fine chamfer. Satin Metal stretches light along the brushing. | Soft Clay, Matte Ceramic, Satin Metal | Quiet bodies and panels; put text on smooth faces, not brushing. |
| **Polished** | Champagne silver | Silver has one gently bowed horizon. On Chrome a dark reflection narrows, reverses and opens up the side. Enamel shows a compact reflection over a solid body. | Soft Polished Metal, Liquid Chrome, Glossy Enamel | Focal objects and controls. No type on reflective metal. |
| **Glassy** | Ice blue | Silver hides the scene, Frosted diffuses it, Liquid keeps the centre clear and bends oblique features at the lip. Ice gathers at the turns. | Silver Glass, Frosted Glass, Liquid Glass | Panes, translucent groups, lenses and optics respectively. |
| Flat | none | Nothing. | | Charts, tables, long text, parents, anything with no reason for a material |

- The family color is part of the material, placed where that material holds color: across Matte bodies, in the lit midtones and edges of Polished, in the edges and thick regions of Glassy. It is never one overlay. Semantic accents, brand colors and states are separate and keep their own meaning.
- One setting scales it: tint strength 1 is the identity, 0 is the monochrome fallback for publication, print and brand palettes. Details: [palettes](references/palettes.md).
- Soft Polished Metal is the standard metal. Use [Liquid Chrome](references/polished.md#reading-liquid-chrome) sparingly. Change the width of the reflection, not the outline of a technical part. A gold stripe is not a reflection.
- Read **only** the file for a family you are about to draw: [matte](references/matte.md), [polished](references/polished.md), [glassy](references/glassy.md).

## Form

| Treatment | What it is | Use it for |
|---|---|---|
| **Planar** | Front-facing; no cast shadow, no curvature shade. Material shows in color, edge and reflection. | Interfaces, dense diagrams, icons, anything small. The default. |
| **Shallow Relief** | The same form with a short shadow and subtle edge shade. | Focal objects, controls, material distinction at larger sizes |
| **Spatial** | Layers or an axonometric view. | Only when depth is the information: layered structure, optical paths, hardware |

Start with proportions, openings, joins and functional edges from the source. If an illustration adds no information, omit it. [Composition](references/composition.md) covers form, grouping and material choice. Use [the selector](references/composition.md#select-a-reference) for a specific question about light or structure. Never browse test fixtures, old exports or another project's illustrations for a shape to reuse.

For a series, [keep one project source](references/composition.md#one-system-several-views). Preserve the approved equipment, proportions, port positions and meanings across views. A detail can omit context, never join the remaining nodes with a new shortcut. Consistency within a series does not make its artwork a default elsewhere.

Use [interlocking links](references/interlocking-links.md) to judge crossings. Determine which part is in front **at each crossing**. Paint the opaque scene before sampling it through glass. Keep contact shade where parts approach, not around every outline. For an editable example, trace the silver hoop through [Across the rim](examples/matter/studio.png).

At 44 and 28 px, redraw the finish at size. Keep the light direction and the identifying cue; drop marks too fine to resolve. At these sizes clear glass keeps a sharp, aligned view rather than forcing a kink. Do not use a subtle finish difference as the only indication of state.

## Information

- On the composite: at least **7:1 primary text, 4.5:1 secondary text, 3:1 essential graphics and functional boundaries**. Use darker ink, not thick outlines on materials.
- Two type sizes, three at most. Charts and tables are flat and precise.
- No text or data on a reflective, refractive or textured face. Labels sit beside it or on a stable plate.
- Connectors are plain lines that end on a functional outline. A reflection or a ray must never read as one.
- One or two accents, each with a meaning, encoded a second way (shape, dash, label).
- Never prism, iridescent, holographic, rainbow, chromatic dispersion or neon.

## Background

Three modes: **Diffuse Haze** (default; a neutral base with broad, soft light fields), **Silk Gradient** (directional, for covers) and **Clean Studio** (one solid neutral, for print, dense interfaces and controlled tests). The canvas stays neutral so the warm and cool families read. Construction, themes and intensity: [backgrounds](references/backgrounds.md).

## Any renderer, natively

Build with what the target edits: SVG paths and text, CSS on real controls, native slide shapes and text boxes, Figma layers, Canvas or shader code, a prompt for an image model. Do not rasterize an editable diagram, slide or interface to get a material. When a target cannot express a property, use the family file's fallback and say what was dropped. Do not install an engine.

For SVG, use `Doc`, `Shape`, `surface`, `layers` and `backdrop` in `tools/matter_svg.py`. [Paint the project's own outline](references/composition.md#geometry), including cutouts. Custom outlines keep the backdrop aligned. Do not round a part to obtain refraction. For HTML, use `assets/matter.css` (`class="m m-<preset>"`, `data-relief`).

For directed figures, [supply project drawing functions](references/composition.md#one-system-several-views) to `draw_diagram`. Pass the resulting scene to [Figma](references/figma.md#diagram-handoff) or the [PowerPoint builder](references/light-slides.md#editable-diagrams). Trace every arrow again after moving equipment.

## Build in Figma

1. **Author at the delivered size.** Build the project's own scene and package it with `write_figma`. Use the [registration study](examples/matter/finish-study.png) to check where a line bends, not to judge the finish. Keep type off the rim.
2. **Send geometry, not a prompt.** In Figma Design or Slides, use the [connector or desktop instructions](references/figma.md). With Muse, confirm the destination and allowed write first. Give it the complete generated program as a private file to execute once. A render is a reference, not a layer to import. The same builder packages your own artwork.
3. **Inspect the created frame or slide.** Check both the transmission and the [finish of the glass](references/glassy.md#judge-the-finish). On Satin Metal, hide the fine brushing: the broad reflection should still describe the finish. Check the hollow masks, editable text and actual small specimens. Return the node link; the sampled glass must be rebuilt after the pane or backdrop moves.

## Inspect, then report

Inspect the real export at full and reduced size. Hide labels and finishes to check visible structure. Where the source gives no visible difference, check the label or stated convention instead; never invent a part. Redraw borrowed examples from the subject. Check joints, corners and contact at full size. Then trace each handoff, read the values and compare materials in grayscale. Repair and render again. [Delivery checks](references/validation.md).

Report **function** and **finish** separately, with the evidence for each. Say which materials and background were used where and why, what stayed editable, what needs rebaking after a move, and which fallback applied. An unseen export has an unverified finish, not a pass.
