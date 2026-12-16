import React, { useEffect, useRef, useState } from "react";
import { GitCommitHorizontal, X } from "lucide-react";

export function CommitDialog({ target, items, onCommit, onClose }) {
  const dialog = useRef(null);
  const [message, setMessage] = useState("docs: update Sunstone screenshots");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { dialog.current.showModal(); }, []);
  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try { await onCommit(message); }
    catch (failure) { setError(failure.message); setBusy(false); }
  };
  return (
    <dialog className="commit-dialog" ref={dialog} aria-labelledby="commit-title"
      onCancel={(event) => { event.preventDefault(); if (!busy) onClose(); }}>
      <form onSubmit={submit}>
        <header className="dialog-header">
          <h2 id="commit-title">Commit selected images</h2>
          <button type="button" className="icon-button" aria-label="Close commit dialog" disabled={busy} onClick={onClose}>
            <X size={20} />
          </button>
        </header>
        <div className="commit-body">
          <dl>
            <dt>Repository</dt><dd>{target.path}</dd>
            <dt>Branch</dt><dd>{target.branch}</dd>
          </dl>
          <p>Replace the selected images and create a local commit on this branch. Other staged files stay outside this commit.</p>
          <ul className="commit-files">{items.map(item => <li key={item.id}>{item.asset}</li>)}</ul>
          <label htmlFor="commit-message">Commit message</label>
          <textarea id="commit-message" value={message} onChange={event => setMessage(event.target.value)} disabled={busy} required maxLength={4000} />
          {error && <div className="notice bad" role="alert">{error}</div>}
        </div>
        <footer className="commit-actions">
          <button type="button" className="button secondary" onClick={onClose} disabled={busy}>Cancel</button>
          <button type="submit" className="button" disabled={busy || !message.trim()}>
            <GitCommitHorizontal size={16} />{busy ? "Committing…" : `Commit ${items.length} ${items.length === 1 ? "image" : "images"}`}
          </button>
        </footer>
      </form>
    </dialog>
  );
}
