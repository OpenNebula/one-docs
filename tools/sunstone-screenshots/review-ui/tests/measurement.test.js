import assert from "node:assert/strict";
import test from "node:test";
import { imagePoint, measurementSnippets, paintedImageBounds, selectionBox } from "../src/measurement.js";

test("fit-mode coordinates exclude letterboxing and use intrinsic image pixels", () => {
  const painted = paintedImageBounds({ left: 100, top: 50, width: 600, height: 600 }, 1600, 900);
  assert.deepEqual(painted, { left: 100, top: 181.25, width: 600, height: 337.5 });
  assert.deepEqual(imagePoint(250, 350, painted, 1600, 900), { x: 400, y: 450 });
  const portrait = paintedImageBounds({ left: 0, top: 0, width: 400, height: 200 }, 100, 200);
  assert.deepEqual(portrait, { left: 150, top: 0, width: 100, height: 200 });
});

test("zoom and scroll offsets do not change the measured image coordinates", () => {
  for (const zoom of [0.25, 1, 1.25, 2]) {
    for (const offset of [{ left: 100, top: 80 }, { left: -250, top: -400 }]) {
      const bounds = { ...offset, width: 1600 * zoom, height: 900 * zoom };
      const point = imagePoint(offset.left + 400 * zoom, offset.top + 180 * zoom, bounds, 1600, 900);
      assert.deepEqual(point, { x: 400, y: 180 });
    }
  }
});

test("reverse drags and drags outside the image yield ordered, clamped pixel bounds", () => {
  const bounds = { left: 40, top: 60, width: 800, height: 450 };
  const start = imagePoint(640, 420, bounds, 1600, 900);
  const outside = imagePoint(-100, -100, bounds, 1600, 900);
  assert.deepEqual(selectionBox(start, outside, 1600, 900), { x1: 0, y1: 0, x2: 1200, y2: 720 });
  assert.deepEqual(selectionBox(outside, start, 1600, 900), { x1: 0, y1: 0, x2: 1200, y2: 720 });
  assert.deepEqual(imagePoint(9999, 9999, bounds, 1600, 900), { x: 1600, y: 900 });
});

test("a click or line does not create an invalid zero-area highlight", () => {
  assert.equal(selectionBox({ x: 10.2, y: 20.5 }, { x: 10.2, y: 20.5 }, 100, 100), null);
  assert.equal(selectionBox({ x: 10, y: 0 }, { x: 10, y: 90 }, 100, 100), null);
  assert.equal(selectionBox({ x: 0, y: 10 }, { x: 90, y: 10 }, 100, 100), null);
  assert.equal(paintedImageBounds({ width: 0, height: 100 }, 100, 100), null);
});

test("fractional drags cover whole pixels without floating-point edge expansion", () => {
  assert.deepEqual(selectionBox({ x: 19.999999999, y: 10 }, { x: 80.000000001, y: 60 }, 100, 100),
    { x1: 20, y1: 10, x2: 80, y2: 60 });
  assert.deepEqual(selectionBox({ x: 20.4, y: 10.2 }, { x: 80.4, y: 60.8 }, 100, 100),
    { x1: 20, y1: 10, x2: 81, y2: 61 });
});

test("copy snippets use recipe edges and highlight corners, with independent image axes", () => {
  const snippets = measurementSnippets({ box: { x1: 200, y1: 90, x2: 1200, y2: 720 }, width: 1600, height: 900 });
  const values = snippets.map((snippet) => JSON.parse(snippet.value));
  assert.deepEqual(values, [
    { clip: { left: 200, top: 90, right: 1200, bottom: 720 } },
    { clip: { leftPercent: 12.5, topPercent: 10, rightPercent: 75, bottomPercent: 80 } },
    { highlights: [{ x1: 200, y1: 90, x2: 1200, y2: 720 }] },
    { highlights: [{ x1Percent: 12.5, y1Percent: 10, x2Percent: 75, y2Percent: 80 }] },
  ]);
});

test("full-image selections keep right and bottom at 100 percent", () => {
  const snippets = measurementSnippets({ box: { x1: 0, y1: 0, x2: 80, y2: 60 }, width: 80, height: 60 });
  assert.deepEqual(JSON.parse(snippets[1].value), { clip: { leftPercent: 0, topPercent: 0, rightPercent: 100, bottomPercent: 100 } });
  assert.deepEqual(JSON.parse(snippets[3].value), { highlights: [{ x1Percent: 0, y1Percent: 0, x2Percent: 100, y2Percent: 100 }] });
});
