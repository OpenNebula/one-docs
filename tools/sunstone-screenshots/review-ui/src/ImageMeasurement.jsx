import React, { useEffect, useRef, useState } from "react";
import { Copy, Check, X } from "lucide-react";
import { imagePoint, measurementSnippets, paintedImageBounds, selectionBox } from "./measurement.js";

export function MeasuredImage({ src, alt, zoom, width, onError, enabled, selection, onSelection }) {
  const surface = useRef(null), image = useRef(null), drag = useRef(null);
  const [geometry, setGeometry] = useState(null);
  const [draft, setDraft] = useState(null);

  const measure = () => {
    const element = image.current;
    if (!element?.naturalWidth || !surface.current) return;
    const bounds = paintedImageBounds(element.getBoundingClientRect(), element.naturalWidth, element.naturalHeight);
    if (!bounds) return;
    const parent = surface.current.getBoundingClientRect();
    setGeometry({ width: element.naturalWidth, height: element.naturalHeight,
      left: bounds.left - parent.left, top: bounds.top - parent.top,
      displayedWidth: bounds.width, displayedHeight: bounds.height });
  };
  useEffect(() => {
    const observer = new ResizeObserver(measure);
    observer.observe(surface.current);
    observer.observe(image.current);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    drag.current = null;
    setDraft(null);
  }, [enabled]);

  const point = (event) => imagePoint(event.clientX, event.clientY,
    event.currentTarget.getBoundingClientRect(), geometry.width, geometry.height);
  const start = (event) => {
    if (event.button !== 0 || !event.isPrimary || drag.current) return;
    event.preventDefault();
    drag.current = { pointerId: event.pointerId, start: point(event) };
    event.currentTarget.setPointerCapture(event.pointerId);
    setDraft(null);
    onSelection(null);
  };
  const move = (event) => {
    if (drag.current?.pointerId !== event.pointerId) return;
    setDraft(selectionBox(drag.current.start, point(event), geometry.width, geometry.height));
  };
  const finish = (event) => {
    if (drag.current?.pointerId !== event.pointerId) return;
    const box = selectionBox(drag.current.start, point(event), geometry.width, geometry.height);
    drag.current = null;
    setDraft(null);
    onSelection(box ? { box, width: geometry.width, height: geometry.height } : null);
    if (event.currentTarget.hasPointerCapture(event.pointerId))
      event.currentTarget.releasePointerCapture(event.pointerId);
  };
  const cancel = () => {
    if (!drag.current) return;
    drag.current = null;
    setDraft(null);
  };
  const box = draft || selection?.box;
  return (
    <div className="image-surface" ref={surface}>
      <img ref={image} src={src} alt={alt} loading="eager" draggable={false}
        onLoad={measure} onError={onError}
        style={zoom !== "fit" ? { width: `${(geometry?.width || width) * zoom}px`, maxWidth: "none", maxHeight: "none" } : undefined}
      />
      {enabled && geometry && (
        <div className="image-measure-layer" aria-label={`Measure ${alt}`} role="group"
          style={{ left: geometry.left, top: geometry.top, width: geometry.displayedWidth, height: geometry.displayedHeight }}
          onPointerDown={start} onPointerMove={move} onPointerUp={finish}
          onPointerCancel={cancel} onLostPointerCapture={cancel}>
          {box && <div className="image-measure-box" style={{
            left: `${box.x1 / geometry.width * 100}%`, top: `${box.y1 / geometry.height * 100}%`,
            width: `${(box.x2 - box.x1) / geometry.width * 100}%`,
            height: `${(box.y2 - box.y1) / geometry.height * 100}%`,
          }} />}
        </div>
      )}
    </div>
  );
}

function CoordinateSnippet({ label, value }) {
  const field = useRef(null);
  const [status, setStatus] = useState("");
  useEffect(() => setStatus(""), [value]);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setStatus("Copied");
    } catch {
      field.current.focus();
      field.current.select();
      setStatus("Text selected. Press Ctrl+C or ⌘C to copy.");
    }
  };
  return (
    <div className="coordinate-snippet">
      <div className="coordinate-snippet-header">
        <label>{label}</label>
        <button type="button" className="coordinate-copy" aria-label={`Copy ${label.toLowerCase()}`} onClick={copy}>
          {status === "Copied" ? <Check size={13} /> : <Copy size={13} />}
          {status === "Copied" ? "Copied" : "Copy"}
        </button>
      </div>
      <textarea ref={field} aria-label={`${label} JSON`} readOnly rows={8} spellCheck={false}
        value={value} onFocus={(event) => event.target.select()} />
      <span className="coordinate-copy-status" role="status">{status}</span>
    </div>
  );
}

export function MeasurementPanel({ selection, onClear }) {
  return (
    <section className="measurement-panel" aria-label="Image box coordinates">
      <div className="measurement-heading">
        <strong>{selection ? `${selection.side === "baseline" ? "Repository" : "Replacement"} · ${selection.width} × ${selection.height} px` : "Draw a box on either image"}</strong>
        {selection && <>
          <span className="measurement-size">{selection.box.x2 - selection.box.x1} × {selection.box.y2 - selection.box.y1} px selected</span>
          <button type="button" className="coordinate-copy" onClick={onClear}><X size={13} />Clear box</button>
        </>}
      </div>
      {selection ? <div className="coordinate-snippets">
        {measurementSnippets(selection).map((snippet) => <CoordinateSnippet key={snippet.label} {...snippet} />)}
      </div> : <p className="measurement-empty">Drag in any direction, then release to get pixel and percentage coordinates. Zoom in for finer control.</p>}
      <p className="measurement-note">Bounds are image-relative. Clips need a full-viewport image; pixel clips also need matching viewport dimensions.</p>
    </section>
  );
}
