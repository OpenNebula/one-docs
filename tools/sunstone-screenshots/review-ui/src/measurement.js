export function paintedImageBounds(bounds, width, height) {
  if (!width || !height || !bounds.width || !bounds.height) return null;
  const scale = Math.min(bounds.width / width, bounds.height / height);
  const paintedWidth = width * scale;
  const paintedHeight = height * scale;
  return {
    left: bounds.left + (bounds.width - paintedWidth) / 2,
    top: bounds.top + (bounds.height - paintedHeight) / 2,
    width: paintedWidth,
    height: paintedHeight,
  };
}

export function imagePoint(clientX, clientY, bounds, width, height) {
  const clamp = (value) => Math.max(0, Math.min(1, value));
  return {
    x: clamp((clientX - bounds.left) / bounds.width) * width,
    y: clamp((clientY - bounds.top) / bounds.height) * height,
  };
}

export function selectionBox(start, end, width, height) {
  if (Math.abs(start.x - end.x) < 1e-7 || Math.abs(start.y - end.y) < 1e-7)
    return null;
  // Avoid adding a pixel because of floating-point error at an exact edge.
  const snap = (value) =>
    Math.abs(value - Math.round(value)) < 1e-7 ? Math.round(value) : value;
  const box = {
    x1: Math.max(0, Math.floor(snap(Math.min(start.x, end.x)))),
    y1: Math.max(0, Math.floor(snap(Math.min(start.y, end.y)))),
    x2: Math.min(width, Math.ceil(snap(Math.max(start.x, end.x)))),
    y2: Math.min(height, Math.ceil(snap(Math.max(start.y, end.y)))),
  };
  return box.x2 > box.x1 && box.y2 > box.y1 ? box : null;
}

export function measurementSnippets({ box, width, height }) {
  const percent = (value, size) => Number(((value / size) * 100).toFixed(8));
  const { x1, y1, x2, y2 } = box;
  const x1Percent = percent(x1, width), y1Percent = percent(y1, height);
  const x2Percent = percent(x2, width), y2Percent = percent(y2, height);
  return [
    ["Clip pixels", { clip: { left: x1, top: y1, right: x2, bottom: y2 } }],
    ["Clip percentages", { clip: {
      leftPercent: x1Percent, topPercent: y1Percent,
      rightPercent: x2Percent, bottomPercent: y2Percent,
    } }],
    ["Highlight pixels", { highlights: [{ x1, y1, x2, y2 }] }],
    ["Highlight percentages", { highlights: [{ x1Percent, y1Percent, x2Percent, y2Percent }] }],
  ].map(([label, value]) => ({ label, value: JSON.stringify(value, null, 2) }));
}
