# Matter Design in Figma

Build the form from the brief or the project's approved artwork. Keep the outline, working parts, material, marks and labels on separate editable layers. A screenshot is not a source of geometry.

## Choose the artwork

For a deliverable, [package the project scene](#author-a-project-scene). Only run the following commands to inspect a material response in isolation:

```sh
python3 tools/build_figma.py materials --output-dir /tmp/matter-board
python3 tools/build_figma.py studio --output-dir /tmp/matter-studio
python3 tools/build_figma.py finish-study --output-dir /tmp/matter-study
python3 tools/build_figma.py glass-registration --output-dir /tmp/matter-ribbon
python3 tools/build_figma.py scale-study --output-dir /tmp/matter-scale
python3 tools/build_figma.py liquid-glass --size 320 160 --output-dir /tmp/matter-glass
python3 tools/build_figma.py liquid-chrome --size 440 440 --output-dir /tmp/matter-chrome
python3 tools/build_figma.py satin-metal --size 364 320 --output-dir /tmp/matter-satin
```

Choose `finish-study` for **Liquid Glass: at the edge**: the same scene bare and under one pane. `materials` is the nine-finish board with large, 44 px and 28 px specimens. For a single preset, specify the **face** size, not its padded canvas. Shrinking a large specimen in Figma retains detail a small one should omit.

Use `glass-registration` to follow the [two silver lines](../examples/matter/glass-registration.png) through the lower-left and upper-right turns. Keep the ribbon in the clean backdrop. Use `scale-study` to compare [the same reflection at three sizes](../examples/matter/scale-study.png). The diameters, ticks and labels remain separate from the finish.

Choose `studio` for [Across the rim](../examples/matter/studio.png): porcelain hides a silver hoop, while the clear disc transmits the hoop and three rules. It uses clean gradient paths for `Silver Hoop`, not a picture of the [spatial study](interlocking-links.md). The builder cannot sample an arbitrary finished material group or a nested `layers()` stack. For a fixed overlap put the visible opaque geometry in `backdrop(..., under=...)`. If the order reverses, resolve the depth at each crossing before drawing.

Each directory contains `source.svg` for comparison, `use-figma.js` for a connector and `code.js` for Figma Desktop. Building is local; it does not contact Figma.

### Author a project scene

After constructing the project's `Doc`, call `write_figma(doc.svg(), output_dir)`. This small registration test demonstrates the interface, not a starting illustration:

```python
from tools.build_figma import write_figma
from tools.matter_svg import FONT, Doc, Shape, backdrop, surface, text

doc = Doc(640, 360, "Lens on a trace", "A registration line crosses a clear lens.")
scene = backdrop(doc, traces="M36 224L604 132")
surface(doc, "liquid-glass", Shape(192, 78, 256, 192), backdrop=scene)
doc.add(f"<g font-family='{FONT}'>", text(36, 324, "Registration line", 20), "</g>")
write_figma(doc.svg(), "/tmp/matter-lens")
```

Put only scenery in `backdrop` (the `scene` group); add labels and functional marks afterwards. Name a custom path or group with `data-layer="…"` if the recipient needs to select it. This builder accepts Matter shapes, text, gradients, masks and clean samples, not arbitrary SVG from the web. If compilation rejects a drawing attribute, use a supported vector construction or disclose the limit; do not silently drop it.

## Draw in the editor

**Muse or another connector with canvas write access:** confirm the file and the permitted change (for example, append one slide, leave previous slides alone). Get permission before transferring a file or writing to the editor. Use only the approved artwork, not other workspace files. Example instruction:

> In the agreed file, execute the complete attached JavaScript once as the body of `use_figma`. Do not redraw, simplify, substitute components or import an image. If code execution is unavailable, stop. Return the created node link, chosen font and omissions. Send a screenshot of that node and inspect its editable text, masks and material details.

For Muse, attach `use-figma.js` as a **private workspace file** that it can read as UTF-8 text and pass directly to its Figma connector. Do not paste a long encoded archive in chat. Large scenes are compressed losslessly to fit the connector; decoding restores layer data, not an image. If the operation times out, look for the named frame or slide and its receipt before trying again. Each successful run creates a new copy.

**Figma Desktop without a connector:** create a local development plugin using Figma's *Plugins → Development → New plugin* flow (a plugin that runs once, no interface). Keep the `id` and `api` from the manifest Figma created. Set `main` to `code.js`, `editorType` to `["figma", "slides"]`, `documentAccess` to `"dynamic-page"` and `networkAccess` to `{"allowedDomains":["none"]}`. Place the generated `code.js` beside that manifest, then run the development plugin in the intended document. No publication or network access is needed. A downloaded `use-figma.js` is a connector body; it is not the desktop entry point.

In Design each run adds a new frame. In Slides it appends a slide and fits the scene without stretching. A single swatch stays at its intended size if it fits. Run once per desired copy; a run does not update a previous one. See Figma's [canvas-write capabilities](https://developers.figma.com/docs/figma-mcp-server/write-to-canvas/), [development manifest](https://developers.figma.com/docs/plugins/manifest/) and [Slides API](https://developers.figma.com/docs/plugins/working-in-slides/).

## Diagram handoff

Build each view from [the same project source](composition.md#one-system-several-views). Package each with `write_figma` and send only the requested views. Each program creates one frame or slide, not a component library.

Select a repeated part in both views. Its body, details and label should move together, and its label should still be text. In `Connections`, inspect each shaft and arrowhead separately. A dashed path still has a solid head. Trace each input to the correct terminal and compare its direction with the project source.

These are **editable vector paths**, not live connectors. For a layout change, update the placement and regenerate the view. Moving just the group does not reroute a shaft, reposition its label or refresh glass. Do not bake a single picture to make the endpoints appear to match.

## Check the result, not the receipt

1. Compare the **editor screenshot of the new node** with the project `source.svg` at the same size. Inspect the silhouette, contacts and distinctive parts at 100% and again at the smallest intended size. Reject any substituted component.
   For a long, low rectangle, check both corner radii. SVG can shorten the vertical radius without shortening the horizontal one. Unequal radii stay vector geometry, not a native rectangle with one radius.
2. Select a label with the text tool and a foreground mark with the move tool. Verify every data mark against its source. Vector marks are not spreadsheet-linked charts. The builder requests Noto Sans, with Inter as its alternate. Inspect baselines and wrapping in the actual editor.
3. For the [glass study](../examples/matter/finish-study.png), follow the level stroke through both sides, then the oblique stroke at the lit corner. Compare the light and dark areas to the bare field: the centre should not move, blur or brighten. The edge should not make a continuous white tube against the dark ground. Open a `Refracted Lip` mask: it must be hollow. Hide `Lip Striae`: the fine polish should disappear without removing the optical bend.
4. On the nine-finish board, compare the 200, 44 and 28 px faces at actual size. Hide Satin Metal’s `Directional Brushing` group: only the fine grain should disappear, not the broad reflection. Neither small size needs grain or rim polish. Frosted Glass softens the trace rather than bending it. Both transmitting glasses sample a **static** scene: rebuild after moving the pane or backdrop. No live refraction effect is attached.
5. In `studio`, select `Silver Hoop` and `Blue Ruling` in `Clean Backdrop`. Inspect the two points where the light on the hoop crosses the glass. A staircase or concentric pale bands on the dark side are defects. Check `Clear Face` separately from `Optical Shoulder`: the first stays sharp, the second contains the masked samples. Rebuild after editing the backdrop rather than moving a sampled copy by hand.
6. For [Liquid Chrome](polished.md#reading-liquid-chrome), trace the narrowing reflection. Hide `Reflection Fold` inside `Flowing Reflection`: only the dark panel should disappear. `Reflected Softbox` and the narrow `Specular Fold` should stay aligned. At a short side below 48 px, the secondary side and floor turns are omitted.

Judge the [finish separately](validation.md#material-review) on the actual editor export. A hollow mask and a straight level stroke do not establish that a rim looks like glass. Compare the lit turn, the quiet return and the bend of the [silver lines](../examples/matter/glass-registration.png) in the exported frame, not a connector preview.

If a connector cannot run the code, use the desktop route. Neither receipt, local preview nor a layer count proves a visual match in Figma.
