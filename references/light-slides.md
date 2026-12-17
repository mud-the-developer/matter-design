# Light presentations

Start with the claim and the evidence. Keep values, units and comparisons Flat. If an illustration helps explain the claim, [design its form](composition.md#design-the-form) from the project source. Do not add an object just to fill the space beside a number.

Use a neutral [Diffuse Haze background](backgrounds.md) or Clean Studio for a dense figure. Keep the plot opaque and the labels off the reflective object. If the background draws attention before the numbers, lower its intensity.

## Editable diagrams

Use [the project drawing](composition.md#one-system-several-views) and [the PowerPoint exporter](../tools/build_diagram_deck.py) with Python, NumPy, Pillow 10.1 or newer, `python-pptx` 1.0.2 and `rsvg-convert`. From the skill root, import `Presentation` from `pptx` and `add_diagram` from `tools.build_diagram_deck`. Create `deck = Presentation()`. For each view call `add_diagram(deck, doc.svg(), nodes, links)` with the exact placements and links passed to `draw_diagram`. Save with `deck.save(...)`. Keep one aspect ratio per deck.

This exporter handles a Matter diagram with the standard `backdrop(doc)` scene, project-rendered parts, directed connections and text. Keep graphics inside their part or the backdrop, not at the document root. Each device has a separate picture fill for the surface, details and shadow. Type, arrows and attachment points are native. Use [Figma layers](figma.md#diagram-handoff) to edit individual marks or grain.

Regenerate older diagrams from their source before exporting. The exporter checks the declared part kind, material, relief, placement, badge and text before adding a slide. It also checks the ordered connections, including which arrows carry labels. Redraw after a change. A matching declaration cannot prove that a custom drawing function still paints the intended body. Inspect the saved fills, not just the arrow endpoints.

Edit a label and reopen the deck. Move a part with its separate caption. Check both ends of every affected arrow and confirm that other inputs are untouched. Text boxes, badges and sampled glass do not follow geometry edits automatically. Rebuild from the source after changing a pane or its backdrop. Different editors can rewrite connection sites.

## Keep the card editable

Bake the material from what is directly behind the card. Put the body into a native rounded rectangle as a stretched picture **fill**, not as a picture of a card with its text. Its corner radius matches the bake: the preset fraction times the shorter side, or an explicit radius. Do not impose a fixed point-size ceiling. Put the separate contact-shadow image behind the rectangle; omit an outline or theme shadow that would blur the type. Text, numbers and marks stay native and sharp. Moving or resizing the card requires a new bake; changing its text does not.

A rounded rectangle already reserves approximately `r × (1 − 1/√2)` on each side for text. Add only the extra padding desired beyond that inset. Do not rely on automatic text shrinking. Reopen the saved slide in the intended viewer, replace a short note with longer text, and check the exported glyphs against those insets using the actual and a wider substitute font. An office-engine render is not a phone or PowerPoint compatibility test.

## Check an editor round trip

After [moving a pane](moving-a-pane.md), inspect its fill and shadow separately. If the deck includes a native chart, edit a value in the recipient's editor and reopen a copy. Check the worksheet, axis scale, labels, title, notes and alternative text. An edit to a cell does not update every reference to that value.
