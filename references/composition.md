# Composition

Start with what the reader needs to distinguish. Work out the subject and layout before opening material studies.

## Design the form

1. **Find the source.** Preserve a supplied drawing or the current project's approved component for that subject. Otherwise inspect the actual part in project photos, drawings or a primary technical source. Identify the proportions, openings, joins and points of contact that explain its function. Cite outside sources when used. Do not trace someone else's artwork or infer hidden construction.
2. **Decide what needs a picture.** A physical package, the operation it performs and the information it carries are different subjects. For an operation, show the change in its input and output. For a measured result, show the evidence. If the source says nothing about the hardware, don't invent terminals, panels or a component count. A short label may be more accurate.
3. **For a new focal illustration, compare two flat studies.** Vary the profile, viewpoint or cut, not the finish. Keep the facts fixed. Cover the labels and reduce both to the smallest intended size. Keep the one whose useful difference survives. Do not redesign supplied art, standard notation or an approved mark just to make it different.
4. **Test the distinction.** Change one fact in the brief to the nearest plausible alternative. Which visible feature must change? Keep the rest fixed. If the same drawing would pass for both, show the difference in the working parts or carry one identifiable input through the operation to each destination. If a distinction cannot be drawn truthfully, label it. Do not invent a detail just to pass the test.
5. **Finish the chosen drawing.** Check openings and joins again after adding light. Put detail at the seam, contact or change in curvature that explains the form. A highlight cannot substitute for a missing part.

## Select a reference

Check which copy of the skill is active. The project may have its own. The user's brief, local sources and `design/PROFILE.md` take precedence over a bundled study. For a series, keep the approved source revision, proportions, ports and role with the project drawing.

From the skill root, `python3 tools/select_reference.py merge --detail equipment` gives structural advice **without an image**. So do `handoff`, `overview-detail`, `optical-path`, `one-result`, `interface` and `--detail inputs`. Do not search for a substitute picture.

For a material question, `--detail control`, `scale`, `curvature`, `refraction`, `glass-quality` or `overlap` selects a reviewed study. Use `refraction` for geometry and `glass-quality` for thickness, light and the transition to the clear centre. [Judge the transition](glassy.md#judge-the-finish) on the export itself. `crossing` selects the curved study for contact and occlusion. Inspect only the relevant cue. If a file is missing or its digest differs, stop using that copy as a reference. Without Python, use the [reference set](validation.md#reference-set). A digest identifies this version's print, not the latest release. Never search test files or old exports for artwork.

## Layout comes first

Pick the form from the job, before any surface:

- **Overview**: a status table to scan one field across items, or a few figures to recall one result each.
- **Comparison**: gain and cost together, with baseline, units and fixed conditions named.
- **Process or architecture**: group operations by where they happen; label each handoff with what crosses the boundary.
- **Progress**: prior state, this period's action, current finding or limit, next decision, on one line of time.

See [choosing the figure](choosing-the-figure.md) for audience and comparison checks.

When the layout is undecided, try two Flat arrangements with identical nodes, directions, labels and emphasis. Change structure, not color: e.g. a horizontal flow with the control path above it versus two aligned lanes. Discard false shortcuts, ambiguous joins, label collisions and clipped text first. Then hide the caption and trace the main path and the exception at publication size. Keep the arrangement that makes both clearest.

Then tighten:

- Cut text that repeats what a picture shows.
- Two type sizes: one for main labels, one for detail. A third only for a title or one hero number.
- Close up whitespace that separates nothing. Size the canvas to the content.
- Vary the containers. A grid of equal cards says every item matters equally; use it only when that is true. Rows, a table, hairlines or unboxed text are often better.
- No decorative gradients, glows or stock 3D shapes. Every tonal change is a material property, the [background](backgrounds.md), or a change of light with a job.

## One system, several views

1. Reuse a project's approved source for the **same subject**. Keep one drawing function or Figma component per form in that project. A matching noun in a different project is not a reason to carry a symbol over.
2. In [the diagram helpers](../tools/diagram.py), `Equipment(kind, label, width, height, material=...)` describes a local part. `kind` is a key you define. Place it with `.at(x, y, scale)`. Enlarge related parts together. Redraw the finish at that size.
3. Each project renderer takes `(doc, scene, placed)`. Read `placed.box` for the final `x, y, width, height`. Draw the body into `doc` using the subject's outlines, pass the clean `scene` as `backdrop` for transmitting glass and return any separate foreground marks as SVG. Keep type outside the body. Give technical shapes their actual corner radius.
4. Define each `Link` once. Its side is the output side; `start` and `end` are fractions of opposite box edges measured from the top or left. Match the box to the functional terminals. A detail retains only the original links whose two endpoints remain.
5. Call `draw_diagram(doc, scene, nodes, links, renderers=project_renderers)` from [the SVG builder](../tools/matter_svg.py). Supply a drawing function for every kind. Route checks reject overlapping equipment, reversed ports, obstructions and intersecting wires. Labels try nearby positions around fixed equipment and along the actual route. If none fits, leave more space and redraw the view. Do not drop a label or move a terminal.
6. Keep names clear of the scene behind the diagram. Pass `label_obstacles=[(x, y, width, height), ...]` to `draw_diagram` for titles, registration marks and other features outside a part. Include each mark's stroke and halo in its box. Labels and captions leave two more drawing units clear. These boxes do not move arrows or equipment.
7. The check estimates text widths, including wide characters. It cannot infer background marks, see inside a custom drawing or predict the recipient's actual font. Inspect the final export for collisions, reading order and real endpoint contact.

## Form: three treatments

| Treatment | Drawn as | Choose it when |
|---|---|---|
| **Planar** | Front-facing. Body color, material edge and reflection; a hairline contact shadow at most. No cast shadow, no curvature shade. (`relief='planar'`, `data-relief="planar"`) | Interfaces, dense diagrams, icons, small components. Start here. |
| **Shallow Relief** | The same silhouette with a short cast shadow, subtle edge shade and a restrained highlight. (`relief='shallow'`, the default of the helpers) | A focal object, a control the hand moves, or a size where the material needs room to show |
| **Spatial** | Real layers or an axonometric plate (`layers()`, `plate()`, `Shape(axo=True)`) | Depth is the information: a layered structure, an optical path, a mechanical or hardware relationship |

A material must stay recognizable in Planar form. If it only reads with a shadow under it, the recipe is wrong, not the treatment.

Use the [current material board](../examples/matter/materials.png) to separate form from finish. At 200 px look at how rapidly a face turns into shade. At 44 and 28 px look for the same broad response without inspecting individual marks. Check a wide and a tall part too: a corner glint must stay on the turn, not become a diagonal slash across a control.

## What a study can tell you

| Inspect | Transfer | Leave behind |
|---|---|---|
| Equal curved surfaces | How the reflection narrows, rolls or breaks at a turn | The outline, pose and number of parts |
| A clear panel over scenery | Which edges bend an oblique line, and where it stays aligned | The registration marks and their arrangement |
| A small control | Which highlights survive reduction, and how to simplify the rim | The control's function, dimensions and placement |
| A finished composition | Relative emphasis, contact, spacing and restraint | Subject matter, icons, layout and decorative motifs |

If an unrelated brief could use the same illustration after changing only its label or color, return to the source. A shared material language does not require shared illustrations.

## Materials by role

| Role | Material | Why |
|---|---|---|
| Canvas | A [background](backgrounds.md) mode | Everything else is judged against it. |
| Parent or group | Secondary Surface with a hairline, or just a hairline | A parent that competes with its children hides the grouping. |
| Text, numbers, chart marks, axes, connectors, arrowheads, icons | Never a material | They are the information. |
| Charts and tables | Flat, on the canvas or on a plain field | A shaded or reflective field changes how values are read. |
| Everything else | By what the thing is: see below | |

Assign a material because of what it says about the object:

- **Matte** for bodies and working surfaces: devices, housings, panels that hold controls. Quiet and safe under text.
- **Polished** for a purposeful focal surface or the part that moves. Enamel can carry a label; metal cannot.
- **Glassy** for what light passes through or what floats over a scene: optics, windows, overlays, navigation over content, remote or virtual services in a diagram.
- **Flat** when there is no such reason. A whole page may stay Flat.

Rules:

- Matched roles get matched materials within the project, also across the pages of a deck. Explain that mapping once. Do not inherit a role assignment from an unrelated figure.
- Material follows hierarchy: the more important the object, the more material it may carry. Never the reverse.
- Not every component needs one. Count the materials on a page; if most surfaces carry one, remove some.
- If an optional material competes with the content, compare the same layout with only that face Flat and keep the clearer one. A material the user asked for is repaired, not silently removed.

## Composition types

Choose from the content. None of these is the default.

| Type | What it looks like |
|---|---|
| **Matte-dominant** | Quiet bodies and panels; a stronger response only where function calls for it |
| **Polished-dominant** | One reflective focal surface, flat type and data |
| **Glassy-dominant** | Visible transmission or diffusion across meaningful scenery |
| **Hybrid** | Different material families distinguish different roles |

Controlled tests hold their layout fixed to isolate the light. Do not copy their grids into production work.

## Starting points

Recommendations, not rules. An explicit request or an approved project baseline wins.

| Work | Start with |
|---|---|
| Scientific figures, technical architectures | Flat information first; add material only when it clarifies a role |
| App interfaces, dashboards | Planar; Matte Ceramic panels, Frosted Glass for overlays, polished or enamel controls, flat data |
| Hardware, industrial visuals | Shallow Relief or Spatial; Satin Metal, Soft Polished Metal, Glossy Enamel |
| Presentations, branding | Lead with the claim or identity. Give a focal illustration space only when it contributes. |
| Charts, data visualization | Flat with selective accents |

## Geometry

- Choose the radius for the part, not its finish. In SVG, `Shape(x, y, w, h)` keeps the Flat radius across finishes. Give `r=` in drawing units to match a source, including `r=0` for a square corner. `specimen=True` on `surface` requests the study proportions on purpose. In HTML set `--m-r` on the control.
- For a cut or curved face, use `surface(doc, material, Shape(x, y, w, h), outline=path, feature_width=web)`. Supply the tight bounds and the project's own SVG path data in document coordinates. Close each loop with `Z`; nested loops cut holes regardless of direction. Do not pass markup, a radius, a blob or a tilted plate. `web` is the width of a slender load-bearing strip in drawing units; omit `feature_width` for a broad face.
- Custom outlines use clipped strokes rather than guessed offsets. Liquid Glass transmits in place on these paths, including at a cut edge. Preserve the openings and disclose the lack of refraction. A blue outline alone fails the [finish review](glassy.md#judge-the-finish). For spatial parts author the side walls separately.
- Never stretch a rendered material. Redraw it at the new size, or rims and reflections distort.
- Connectors end on the functional outline of a shape, with the label clear of the arrowhead.

## Lighting

- One light for the whole scene, from above and slightly left. Shadows fall down and slightly right; highlights sit top-left.
- A surface is five separate contributions, tuned one at a time: base color, broad form shading, reflected light or specular, edge and thickness cues, contact shading. Weak definition is fixed in the one that is weak, never by darkening every edge, brightening every highlight or deepening every shadow.
- Detail belongs where the form changes: edge turns, corners, joints. Broad faces stay calm, with clean midtones.
- Edge brightness follows the light: strongest on the lit corner turn, quiet along the sides, a faint reflex on the far side. A highlight takes its shape from the surface it sits on.
- All polished objects reflect one painted studio, so their highlights sit on the same side.
- Shadows stay short. If a shadow is the first thing seen, halve it, or go Planar. Contact shading appears only where parts really meet, darkest at the joint and gone within a few pixels.
- Edge lines keep their weight relative to the object: a small part gets a thinner line, not the same one.
- Place purposeful local features (traces, rays, controls) only where Frosted or Liquid Glass needs real detail to diffuse or bend.

For overlaps, first render the opaque scene alone. At each joint, identify the front edge and where it stops casting shade. Then sample the visible scene through the glass and add the glass reflections **last**, so they cannot distort themselves. A fixed front-to-back stack works for plates or a [lens over a hoop](../examples/matter/studio.svg). When the order reverses along a part, split the paths at the crossings or resolve depth per sample as in [the chain](interlocking-links.md). Never imply a physical joint by laying one complete ring on another.

## Density

- Diagrams: about 9 pt minimum at print size; reflow for a narrow column instead of shrinking.
- Interfaces: controls at least 44 × 44 CSS px where space allows, a visible focus ring, and state shown by more than a brighter rim.
- Slides: one claim per slide; the number or picture leads and the chart stays flat.

## Typography

Use the project's typeface. Otherwise a neutral sans (Inter, then the system sans). Weight carries emphasis before size does. Fit text with the real font and check once with a wider substitute; do not rely on autofit. Labels are English unless the artifact is in another language.
