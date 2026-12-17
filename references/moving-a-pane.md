# Moving a glass node in a slide

In an [editable diagram](light-slides.md#editable-diagrams), move one part and save a copy. Check that each incoming arrow ends on the original input and each outgoing arrow still reaches its destination. Check other inputs as well. Rebuild sampled surfaces from the project drawing after changing the geometry.

For standalone rounded panes built with [`tools.build_slide`](../tools/build_slide.py), keep an uncropped full-slide picture named `Clean scene` at the origin, at two pixels per point. Supply its RGB pixels to `pane` as a float array in the range 0 to 1. Keep the separate shadow and give every pane a unique name. Use the `modes` section of [the presets](presets.json) as `presets`.

After an edit, call `registrations(slide, modes, presets)` with a mapping from pane names to preset keys (`silver`, `frosted` or `liquid`). It returns the names of panes whose baked fill or shadow no longer matches. Pass `repair=True` to refresh those panes without rewriting their text. Save a copy, reopen it and check again. Editing text alone needs no refresh.

This check requires the original names, unrotated panes and the same background scale. It does not repair arbitrary slides, groups or flattened artwork. [Inspect the bend](glassy.md#judge-the-finish) on the actual export.
