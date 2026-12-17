async function buildMatter(scene) {
  const inSlides = figma.editorType === 'slides';
  if (!inSlides && figma.editorType !== 'figma') {
    throw new Error('Matter requires Figma Design or Figma Slides.');
  }

  const weights = new Set();
  function collect(nodes) {
    for (const spec of nodes) {
      if (spec.kind === 'text') weights.add(spec.weight);
      if (spec.kind === 'group') collect(spec.children);
    }
  }
  collect(scene.nodes);
  let fontFamily = null;
  let baseline = 0;
  let faces;
  if (weights.size) {
    const available = await figma.listAvailableFontsAsync();
    const styleWeights = { regular: 400, normal: 400, medium: 500, semibold: 600, demibold: 600, bold: 700 };
    // Alphabetic baseline relative to the top of a 1em line box; Noto Sans 1069/293.
    for (const [family, ascent] of [['Noto Sans', 0.888], ['Inter', 0.864]]) {
      const styles = new Map();
      for (const { fontName } of available) {
        if (fontName.family !== family) continue;
        const weight = styleWeights[fontName.style.toLowerCase().replace(/[ -]/g, '')];
        if (weights.has(weight)) styles.set(weight, fontName);
      }
      if (styles.size === weights.size) {
        fontFamily = family;
        baseline = ascent;
        faces = styles;
        break;
      }
    }
    if (!faces) {
      throw new Error(`Matter requires Noto Sans or Inter at weights ${[...weights].join(', ')}.`);
    }
    await Promise.all([...faces.values()].map(face => figma.loadFontAsync(face)));
  }

  function solid(hex) {
    const rgb = parseInt(hex.slice(1), 16);
    return { type: 'SOLID', color: { r: (rgb >> 16) / 255, g: ((rgb >> 8) & 255) / 255, b: (rgb & 255) / 255 } };
  }

  let x = 0, y = 0;
  if (!inSlides) {
    const center = figma.viewport.center;
    x = center.x - scene.width / 2;
    y = center.y - scene.height / 2;
    for (const child of figma.currentPage.children) {
      if (!child.visible) continue;
      const layout = child.absoluteBoundingBox;
      const ink = 'absoluteRenderBounds' in child ? child.absoluteRenderBounds : null;
      if (layout) x = Math.max(x, layout.x + layout.width + 96);
      if (ink) x = Math.max(x, ink.x + ink.width + 96);
    }
  }

  const svgStart = `<svg xmlns="http://www.w3.org/2000/svg" width="${scene.width}" height="${scene.height}" viewBox="0 0 ${scene.width} ${scene.height}">`;
  const blurPerSigma = 2.3;
  let slide, root, pending;

  // A creation can auto-parent on the page. Keep it owned until the work frame owns it.
  function attachPending() {
    const node = pending;
    root.appendChild(node);
    pending = null;
    return node;
  }

  function importVector(spec, asMask) {
    const defs = spec.refs?.length ? `<defs>${spec.refs.map(id => scene.defs[id]).join('')}</defs>` : '';
    const frame = pending = figma.createNodeFromSvg(svgStart + defs + spec.markup + '</svg>');
    let children = frame.children.slice();
    if (!children.length) throw new Error(`Cannot import Matter vector: ${spec.name}.`);
    if (asMask && (children.length !== 1 || children[0].type !== 'VECTOR')) {
      children = [figma.flatten(children, frame)];
    }
    for (const child of children) {
      // The import frame's local coordinates are the SVG viewport, not its page placement.
      const transform = child.relativeTransform;
      if (asMask) {
        const paths = child.vectorPaths;
        if (paths.length !== 1 || paths[0].windingRule !== 'EVENODD') {
          // A ring's contours must participate in one parity test, not two separate fills.
          child.vectorPaths = [{ windingRule: 'EVENODD', data: paths.map(path => path.data).join(' ') }];
        }
      }
      root.appendChild(child);
      child.relativeTransform = transform;
    }
    frame.remove();
    pending = null;
    return children.length === 1 ? children[0] : figma.group(children, root);
  }

  function build(spec) {
    let node;
    switch (spec.kind) {
      case 'group': {
        const mask = spec.mask ? importVector(spec.mask, true) : null;
        if (mask) mask.name = spec.mask.name;
        const children = mask ? [mask] : [];
        for (const child of spec.children) children.push(build(child));
        node = figma.group(children, root);
        // A bottommost mask affects only siblings in this group; the rest of the frame is untouched.
        if (mask) {
          mask.isMask = true;
          mask.maskType = 'ALPHA';
        }
        break;
      }
      case 'vector':
        node = importVector(spec, false);
        if (spec.dash) {
          if (!('dashPattern' in node)) throw new Error(`Cannot dash Matter vector: ${spec.name}.`);
          node.dashPattern = spec.dash;
        }
        break;
      case 'rect':
      case 'ellipse':
        pending = spec.kind === 'rect' ? figma.createRectangle() : figma.createEllipse();
        node = attachPending();
        node.resize(spec.w, spec.h);
        node.x = spec.x;
        node.y = spec.y;
        node.fills = [solid(spec.fill)];
        if (spec.kind === 'rect' && spec.radius !== undefined) node.cornerRadius = spec.radius;
        if (spec.stroke) {
          node.strokes = [solid(spec.stroke)];
          node.strokeWeight = spec.sw ?? 1;
          node.strokeAlign = 'CENTER';
        }
        break;
      case 'text': {
        pending = figma.createText();
        pending.fontName = faces.get(spec.weight);
        node = attachPending();
        node.fontSize = spec.size;
        node.lineHeight = { unit: 'PERCENT', value: 100 };
        node.textAutoResize = 'WIDTH_AND_HEIGHT';
        node.characters = spec.text;
        node.fills = [solid(spec.fill)];
        const anchor = spec.anchor === 'end' ? 1 : spec.anchor === 'middle' ? 0.5 : 0;
        node.x = spec.x - anchor * node.width;
        node.y = spec.y - baseline * spec.size;
        break;
      }
      default:
        throw new Error(`Unsupported Matter layer: ${spec.kind}.`);
    }
    node.name = spec.name;
    if (spec.blur) node.effects = [{ type: 'LAYER_BLUR', blurType: 'NORMAL', radius: blurPerSigma * spec.blur, visible: true }];
    return node;
  }

  try {
    if (inSlides) {
      slide = figma.createSlide();
      slide.name = scene.name;
      slide.fills = [solid('#F1F2F3')];
    }
    root = figma.createFrame();
    if (slide) slide.appendChild(root);
    root.name = scene.name;
    root.resize(scene.width, scene.height);
    root.fills = [];
    root.clipsContent = true;
    root.x = x;
    root.y = y;
    for (const spec of scene.nodes) build(spec);

    if (slide) {
      const scale = Math.min(slide.width / scene.width, slide.height / scene.height, scene.swatch ? 1 : Infinity);
      if (scale !== 1) root.rescale(scale);
      root.x = (slide.width - root.width) / 2;
      root.y = (slide.height - root.height) / 2;
    }
    figma.viewport.scrollAndZoomIntoView([slide ?? root]);
    return {
      rootId: root.id,
      slideId: slide?.id ?? null,
      fontFamily,
      fontFallback: fontFamily === 'Inter',
      omissions: scene.omissions ?? [],
    };
  } catch (error) {
    if (pending && !pending.removed) pending.remove();
    if (root && !root.removed) root.remove();
    if (slide && !slide.removed) slide.remove();
    throw error;
  }
}
