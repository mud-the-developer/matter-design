# Interlocking links: porcelain, silver and glass

Follow the three blue lines from left to right. Porcelain and silver hide them. Through the glass you can still count all three, but their path bends. Now cover the lines and look at the light: the first ring has no sharp highlight, the second reflects a narrow band, and the last lets the silver show through.

## All nine on the same curves

Read **down a column** to compare finishes. Each ring keeps its pose, both crossings and the same light.

| Row | Left | Centre | Right |
|---|---|---|---|
| 1 | Matte Ceramic | Soft Polished Metal | Liquid Glass |
| 2 | Soft Clay | Liquid Chrome | Frosted Glass |
| 3 | Satin Metal | Glossy Enamel | Silver Glass |

![Three rows of links on light paper, with the same three blue lines behind each chain.](../examples/matter/links-study.png)

On [dark paper](../examples/matter/links-study-dark.png), look through the right link. The ruling is sharp and bent, then softened to a blue patch, then hidden. In the middle, follow the narrow light on silver. On chrome the charcoal reflection below it widens at the left turn, narrows across the front and opens again near the frosted link. Its width follows the reflected direction around the tube, not a stripe drawn across the page. Enamel reflects a compact light, not a whole silver room. On the left, clay rolls into shade earlier than porcelain and the brushed lay follows the tube around the bend.

For controls, use the [current material board](../examples/matter/materials.png), not a scaled-down ring. For native vectors, [Across the rim](../examples/matter/studio.svg) puts a silver hoop **behind** both discs. The glass samples the hoop and the ruling together. Unlike this chain, their front-to-back order never reverses.

## Why a chain

A ring gives light a whole curve to travel around. Repeating the same contour isolates the finish without introducing labels or working parts.

The rings interlock rather than sitting in separate swatches. That gives the glass two quite different things to act on: a straight line and the curved edge of its silver neighbor. It also gives [Spatial form](composition.md#form-three-treatments) a job. A stack of three complete silhouettes would put one link in front of the next at **both** crossings.

## Build the scene from the back forward

1. **Set the crossings.** In `link()`, the centerline of each ring has radius 1. The tube radius is 0.318 and the centers are 1.327 apart. Tilt the two outer rings by 34° and the middle one by −56° about their shared axis. The planes meet at a right angle. `front()` sweeps a ball around each circle and keeps the nearest depth at each pixel. Check that the silver passes behind the porcelain at one crossing and in front at the other.
2. **Draw one ground.** Put soft shadows down and to the right. Run three parallel lines of `#496FBC` across the full width. They are scenery, not data or connectors. A legend, label or connector would go above the glass, unwarped.
3. **Finish the two opaque links.** Keep the upper-left light consistent. Paint the visible porcelain and silver even where the glass will later cover them. Short shadows where the links approach one another help separate the two pale surfaces.
4. **Sample, then light the glass.** For each visible point on the glass, `glass()` looks up a pixel in that completed scene. The surface normal tells it which way to look. The offset grows toward a grazing edge and falls to zero where the tube faces the viewer head-on. Read all those pixels before writing the glass, then add the cool edge and interrupted white reflections. Otherwise a reflection can get sampled back into itself.

## Put the color where the light changes

| Link | What to tune | What to avoid |
|---|---|---|
| [Matte](matte.md) · porcelain | `porcelain()` spreads a little warmth across the body and lets the shade run cool. | A sharp white stripe makes it read as enamel. |
| [Polished](polished.md) · silver | `studio()` maps the reflected view to a painted horizon. `silver()` puts champagne beside the bright edge and keeps the shadow neutral. | Warming the whole tube turns it gold. |
| [Glassy](glassy.md#transmission-needs-a-scene) · clear glass | Keep the view through the tube open. Concentrate ice blue at the inner and outer turns. | A uniform white outline hides the difference between a reflection and an edge. |

This is a custom raster illustration. It follows the [placement of the family colors](palettes.md#material-color), not the exact gradient stops of the nine SVG and CSS presets. The builder uses its own color ramps, so `--tint-strength` does not apply. The offset is a drawing technique, not a ray trace or a live browser effect.

![The same nine finishes on dark paper. The three blue lines bend, diffuse or disappear in the right column.](../examples/matter/links-study-dark.png)

## Rebuild and inspect

From the repository root, with Python 3, NumPy, Pillow and `rsvg-convert` available:

```sh
python3 tools/build_links.py --output-dir /tmp/matter-links
```

[The builder](../tools/build_links.py) adapts `scripts/project-plates/matter_links.py` from the mud blog. It draws each row at 2560 × 1440, reduces once with Lanczos filtering and places the artwork on two solid papers. Rebuild both `links-study.png` and `links-study-dark.png` after moving a ring or a line: the glass contains its view of the scene.

- Compare both prints at full size and about one third size. On the bare papers the blue lines have **4.50:1** contrast against `#F5F5F5` and **3.75:1** against `#141416`. Those numbers exclude the transmitted sections. At phone width, check that three lines still emerge on the right.
- View a grayscale copy. The soft roll of light, the narrow reflection and the bent lines should still separate the materials. If the glass fails this check, fix the sample before increasing the tint.
- For a pixel comparison, use the same rendering stack: NumPy 2.5.1, Pillow 12.3.0, librsvg 2.62.3 and Cairo 1.18.4. Other versions can round edge pixels differently.
