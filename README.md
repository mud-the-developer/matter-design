# Matter Design

**Matte. Polished. Glassy.** Distinct Materials. Minimal Forms. Sharp Information.

One portable design skill built on three material families, each with its own color and its own way of handling light: porcelain-white Matte, champagne-silver Polished and ice-blue Glassy. Forms are simple and mostly planar; text, data and connectors stay flat and sharp.

## Explore the finishes

[![The material explorer shows Liquid Glass on a curved link, alongside the nine selectable finishes.](examples/matter/app.png)](examples/matter/app.html)

Open [the explorer](examples/matter/app.html) locally. Choose a finish to see it on the left, middle or right link. Switch to dark paper to see which edges disappear. **Refraction** follows a line through a pane. **Scale** compares the same reflection at three sizes. Both link to editable vector drawings.

## Start with your subject

Matter supplies finishes, not a library of illustrations. Start with the brief, an approved project drawing or the actual construction of the subject. For an abstract operation, show what changes instead of inventing a machine. [Compare the forms without lighting](references/composition.md#design-the-form) before choosing a finish.

For a series, keep the same project drawing and connection points across views. For a new project, start from its own sources. The examples here show how light behaves, not which object to draw.

## Reference set

Use [the selector](references/composition.md#select-a-reference) for one question at a time. `python3 tools/select_reference.py merge --detail equipment` returns structural advice without a picture. Use `--detail refraction` to check where a line bends, `--detail glass-quality` to check how it turns through the rim and `--detail scale` to inspect the finish at small sizes.

| Study | What to inspect | Source |
|---|---|---|
| [Material board](examples/matter/materials.png) | Controlled test: nine presets at three sizes with their usual corner radii | `tools/matter_svg.py`, [SVG](examples/matter/materials.svg) |
| [Curved surfaces](examples/matter/links-study.png) | Grain, reflection and transmission on the same contour | [Construction](references/interlocking-links.md) |
| [At the edge](examples/matter/finish-study.png) | A normal and an oblique crossing at the lip of a clear pane | [SVG](examples/matter/finish-study.svg) |
| [Through glass](examples/matter/glass-registration.png) | The silver lines bend through the rim while the horizontal rule stays level | [SVG](examples/matter/glass-registration.svg) · [Figma builder](references/figma.md#choose-the-artwork) |
| [Polished at scale](examples/matter/scale-study.png) | The same bowed reflection on 200, 44 and 28 pixel discs | [SVG](examples/matter/scale-study.svg) |
| [Across the rim](examples/matter/studio.png) | Occlusion and transmission over a curved surface | [SVG](examples/matter/studio.svg) |

### Inspect a finish

- **Curved parts:** Compare the nine finishes on [light](examples/matter/links-study.png) and [dark](examples/matter/links-study-dark.png) paper. For an editable crossing, open [Across the rim](examples/matter/studio.svg) or [build it in Figma](references/figma.md).
- **Liquid Glass:** Trace the two silver lines through the [lower left and upper right turns](examples/matter/glass-registration.png). They should bend together without a stair or a second image. Check placement against the [bare field](examples/matter/finish-study.png), then [judge the finish](references/glassy.md#judge-the-finish) on the actual export.

## Read, then build

- Start with [the skill](SKILL.md). It loads a family file only when you draw that family: [matte](references/matte.md), [polished](references/polished.md), [glassy](references/glassy.md); plus [composition](references/composition.md), [backgrounds](references/backgrounds.md) and [palettes](references/palettes.md).
- **SVG:** `python3 tools/matter_svg.py --output-dir /tmp/matter --png` rebuilds the material studies (standard library; `--png` needs `rsvg-convert`). `--contrast soft|balanced|sharp`, `--background haze|silk|studio`, `--intensity 0..1` and `--tint-strength 0..1` override one axis each. Apply `surface` and `layers` to your own geometry.
- **Diagrams:** [define the parts and ports](references/composition.md#one-system-several-views) in your project. `draw_diagram` requires your drawing functions; it cannot pick a symbol from a category name. Use the same scene for [PowerPoint](references/light-slides.md#editable-diagrams) and Figma.
- **HTML:** link [matter.css](assets/matter.css) and add `class="m m-matte-ceramic"` (or any preset) to an element. Set `data-relief="planar"` where depth says nothing, and `data-background="haze|silk|studio"`, optionally `data-theme="dark"`, `--m-intensity` and `--m-tint-strength`, on the canvas element.
- **Figma Design / Slides, including Muse:** [package your own scene](references/figma.md) with `write_figma`. The command-line studies let you check finishes at their actual size. Text, masks, rim polish and grain remain separate layers.

### Figures and technical checks

- [Choosing a figure](references/choosing-the-figure.md) covers comparisons, paired observations and handoffs. Keep data marks Flat.
- [Light slides](references/light-slides.md) separates editable content from a baked finish. [Moving a pane](references/moving-a-pane.md) tests whether connectors and glass stay aligned after an edit.
- [Raster tuning](references/glassy-raster.md) explains how to test diffusion and displacement on your own scene.

## Install as a skill

Use the `matter-design/` folder with `SKILL.md` at its root. For portable archives include `LICENSE`, `README.md`, `SKILL.md`, `agents/`, `compat/`, `references/`, `examples/`, `assets/` and `tools/`. Omit `tests/` and `experiments/`.

For agents that discover project-local skills under `.agents/skills`, run this from the **target project's root**:

```sh
mkdir -p .agents/skills
git clone --sparse https://github.com/mud-the-developer/matter-design.git .agents/skills/matter-design
git -C .agents/skills/matter-design sparse-checkout set agents compat references examples assets tools
```

For another host, place the same checkout in its skill directory under the name `matter-design`, reload skill discovery and check that the resolved `SKILL.md` is the one you cloned. Do not overwrite a managed installation; test in a separate project or profile first.

### Coming from `glass-design`

For an explicit legacy invocation, install the entry **next to** `matter-design`. If an old installation is managed, migrate through its owner instead. For an unmanaged copy, first move the old folder outside skill discovery to a fresh backup directory:

```sh
(
  if test -e .agents/skills/glass-design; then
    backup=$(mktemp -d .agents/glass-backup.XXXXXX) && mv .agents/skills/glass-design "$backup/" || exit 1
  fi
  cp -R .agents/skills/matter-design/compat/glass-design .agents/skills/glass-design
)
```

The entry has no rules of its own: it sends the agent to `matter-design` with Silver Glass as the default material, and maps Plain to Flat and Optical Glass to Liquid Glass. Silver Glass is now ice blue at its lateral edges; tint strength 0 gives the neutral look back, with the darker lateral rim kept. The raster preset key `optical` in `references/presets.json` is now `liquid`.

Example requests: “Make this measurement diagram readable at print size.” “Restyle the dashboard; the controls should feel physical.” “Give this launch slide one polished metal hero object.” “Match the refraction in this icon on the actual hero background.”

## License

The [MIT License](LICENSE) covers the original code and instructions, including the skill, reference text, scripts and styles. Keep this README and the license with portable copies.

The example artwork (including the images and vector studies under `examples/` and any artwork in `assets/`) is for reference. You may redistribute it unchanged with the tool, but the MIT grant does not cover separate reuse of the artwork or its depicted subjects. This does not restrict original work you create with the tools. Third-party material remains subject to its own terms.
