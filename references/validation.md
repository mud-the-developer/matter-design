# Validation

Read this when checking a deliverable, or when changing the skill itself. Never report a visual result you did not look at: say "not rendered" and describe the intent instead.

## Check a deliverable

Render the real output and look at it at delivery size, at about one third of that size, and at the size of its smallest component.

Measure primary text at **7:1**, secondary text at **4.5:1**, and essential marks, controls and functional boundaries at **3:1** minimum. Compare solid stroke pixels with the adjacent composite, or an identically registered export without ink. Use linearized sRGB relative luminance: `(lighter + 0.05) / (darker + 0.05)`. Test the least favorable location, including highlights and background fields.

| Look for | Pass when |
|---|---|
| Content preserved | Every label, value, unit, group, arrow direction and state from the source is present and unchanged. |
| Hierarchy | The focal object is seen first; parents recede; information is read before material. |
| Family identity | With labels covered, Matte reads white, Polished reads warm silver, Glassy reads ice blue, at full size and at small component size. |
| Material behavior | Check what the surface does to the background. Frosted diffuses it. On a supported Liquid lens an oblique crossing bends at the lip and a normal one stays straight. Check the centre, every opening and any [aligned fallback](glassy.md#build-it). |
| Color placement | No uniform overlay. Polished shade is neutral, not brown; glass centres are near neutral, not blue; matte is white, not gray. |
| Form origin | The outline is justified by the brief, a verified subject or this project's approved original. A borrowed example with a new label, scale or finish fails. |
| Form and craft | At one third and minimum size, hide labels to check the distinguishing structure. If the source gives no visible difference, verify the label or convention instead. No invented detail or gratuitous depth. Check joints and turns at full size. A finish swap must not change the silhouette, fill a hole or move a terminal. |
| Series | Shared parts come from the same project source and keep their ports. A recognizable drawing from another project is not a substitute. |
| Purposeful material | Each material can be explained by the object's role. Data, text and connectors carry none. |
| Background | Neutral; luminance stable behind information; no grain, visible field boundary or banding. See [backgrounds](backgrounds.md). |
| Typography | Text fits in the real font and a wider substitute; two sizes, at most three; nothing sits on a rim, reflection or refraction. |
| Geometry | Nothing overlaps or leaves the canvas; arrowheads land on outlines; labels clear arrowheads. |
| Editability | Text is text, shapes are shapes. Anything baked is named, with how to rebake it. |
| Interface only | Targets about 44 px, visible focus, state shown by more than a rim, opaque fallback still usable. |

For raster glass, blur calibration and same-size comparison with a supplied target: [raster tuning](glassy-raster.md).

## Material review

Give two verdicts: **Function** and **Finish**. Each is **pass**, **fail** or **unverified**. State the export and size inspected, one observation behind each verdict and any limitation. Both must pass before accepting a finished deliverable or adding or replacing a reference print. A correct file, passing tests or approval of the code cannot override a failed or unseen finish.

1. **Function:** trace the content and connections, inspect editable parts in the required format and check registration against the source. A decoded layer preview is not a screenshot of an editor.
2. **Finish:** compare the actual export with the [material board](../examples/matter/materials.png) at delivery size, one third and the smallest intended size. Cover labels, look in grayscale and follow the light through a turn. Matte should scatter light, polished metal should reflect its surroundings, and glass should have visible thickness without a glowing border. For Liquid Glass use the [finish criteria](glassy.md#judge-the-finish). Inspect the result before consulting test scores.
3. **Resolve disagreements:** fix the failing property without changing the subject. Reopen the new export. For a change to a material standard, have a second reader judge the images without the test result or revision names. Record what they saw; an unavailable review stays unverified.

Check the [ribbon print](../examples/matter/glass-registration.png) separately from the automatically rebuilt boards. Inspect the upper diagonal and both silver lines at the corners. A notch, double image or swollen line fails even if the centre is perfectly aligned. Replace a print and its selector digest only after both verdicts pass.

## Reference set

For new work, [establish the subject first](composition.md#design-the-form). Inspect only the needed light or surface behavior below. No print licenses reuse of its depicted objects. Only add a design input after reviewing what it teaches about a finish independently of its subject. Validate the selected print's SHA-256 digest in `tools/select_reference.py`; never approve bytes from a failing installation.

| Reference | Kind | Shows |
|---|---|---|
| [Material board](../examples/matter/materials.png) | Controlled test, SVG | Nine presets with their usual radii over one trace, each with a 44 px and a 28 px planar specimen; Flat |
| [Across the rim](../examples/matter/studio.png) | Editable SVG and Figma source | The same curved silver reflection and three oblique rules behind a solid part and a clear one |
| [Liquid Glass: at the edge](../examples/matter/finish-study.png) | Controlled test, SVG and native Figma | Identical registration marks on light and dark grounds, bare and under one pane: a level stroke, an oblique corner crossing and clear-centre controls |
| [Through glass](../examples/matter/glass-registration.png) | [Editable SVG](../examples/matter/glass-registration.svg) and Figma source | Follow the strokes around the lit turn and into the clear centre. The horizontal rule stays level. |
| [Polished at scale](../examples/matter/scale-study.png) | [Editable SVG](../examples/matter/scale-study.svg) and Figma source | A bowed reflection at three sizes. Each rule spans the corresponding disc. |
| [CSS materials](../examples/matter/materials.html) | Browser specimens | Every preset in Shallow Relief, Planar and two control sizes |
| [Interlocking links](interlocking-links.md) | Spatial illustration, raster | All nine finishes on the same curves on [light](../examples/matter/links-study.png) and [dark](../examples/matter/links-study-dark.png) paper |
| [Material explorer](../examples/matter/app.html) | [Browser preview](../examples/matter/app.png) | Switch the curved finishes and paper, then compare the editable refraction and scale studies. |

## Rebuild from a repository checkout

```sh
python3 tools/matter_svg.py --output-dir /tmp/full --png            # needs rsvg-convert
python3 tools/matter_svg.py --output-dir /tmp/mono --png --tint-strength 0
python3 tools/matter_svg.py --output-dir /tmp/alt --background silk --intensity .6 --contrast sharp
python3 tools/build_links.py --output-dir examples/matter  # NumPy, Pillow, rsvg-convert
python3 tools/build_figma.py glass-registration --output-dir /tmp/matter-ribbon
rsvg-convert /tmp/matter-ribbon/source.svg -o /tmp/matter-ribbon/print.png  # review before replacing the print and SVG
cd examples/matter
cp /tmp/full/{materials,finish-study,studio,scale-study}.{svg,png} /tmp/full/materials-dark.svg .
chromium --headless --hide-scrollbars --window-size=1440,900 --screenshot=app.png "file://$PWD/app.html"
cd ../..
python3 tools/build_figma.py finish-study --output-dir /tmp/matter-study
python3 tools/build_figma.py studio --output-dir /tmp/matter-studio
python3 tools/build_figma.py scale-study --output-dir /tmp/matter-scale
uv run --with pytest --with pyyaml --with pillow --with numpy --with python-pptx python -m pytest -q tests/test_matter.py tests/test_figma.py tests/test_diagram.py tests/test_diagram_deck.py tests/test_materials.py tests/test_handoff.py
uv run --with pytest --with pillow python -m pytest -q tests/test_faceted_glass.py  # full checkout only, experimental
```

`app.html` and `materials.html` accept `?tint-strength=0` for the live browser specimens. The pre-rendered studies keep their authored colors. `app.html` also accepts `?contrast=`, `?background=`, `?theme=dark` and `?intensity=`. Tests check structure, registration, size-dependent detail and the pixels reconstructed from packed Figma layers. That reconstruction is not an editor screenshot.

## Reading the current comparisons

The [curved study](interlocking-links.md) varies the finish on a fixed three-dimensional part. In grayscale the dark reflection on chrome should narrow, then turn up the side.

The metal test in `tests/test_figma.py` separately renders Soft Polished Metal, Liquid Chrome and the opt-in Mirror Chrome on identical 200 px discs with tint off. Inside each disc, Liquid Chrome must reach a deeper shade than soft silver but stay at least 20 gray levels lighter than the mirror at the darkest point. Less than a quarter of its sampled face may fall below 128 on the 0–255 scale. These limits keep the illustrations distinct; they do not measure physical reflectance or viewer preference.

Compare the width of the lower shade on clay and ceramic, the direction of the folds on the two metals and the visibility of the ruling through each glass. Check on dark paper and in grayscale. The two unglazed whites remain close at small sizes. Sheen alone is not a reliable state indicator. These are qualitative comparisons, not a recognition or preference study.

The web examples approximate the reflection with curved gradients. They cannot displace a live backdrop. Figma uses native layers with static samples. Compare the [actual editor export](figma.md#check-the-result-not-the-receipt) with its source; a local reconstruction cannot certify a live editor, a different browser or a printed result.

On dark backgrounds, Frosted Glass can let enough of the scene through to drop primary text below **7:1**. Measure the weakest point under the text or use Silver Glass for a stable reading surface. In the [explorer](../examples/matter/app.html), the labels sit outside the finishes on the neutral canvas.

**Not verified by these comparisons:** the nine-finish recipes for PowerPoint, Canvas, WebGL and image models, or simulated color-vision differences. The [PowerPoint checks](light-slides.md#editable-diagrams) test editing and alignment, not visual fidelity.
