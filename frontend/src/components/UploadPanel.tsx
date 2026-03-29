import { useState } from "react";
import { uploadMeeting } from "../api";
import type { IngestResponse } from "../api";

export default function UploadPanel() {
  const [title, setTitle] = useState("");
  const [transcript, setTranscript] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<IngestResponse | null>(null);
  const [error, setError] = useState("");

  async function handleUpload() {
    if (!title.trim() || !transcript.trim()) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const res = await uploadMeeting(title, transcript);
      setResult(res);
      setTitle("");
      setTranscript("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="panel">
      <h2>Upload Transcript</h2>
      <input
        type="text"
        placeholder="Meeting title"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        disabled={loading}
      />
      <textarea
        placeholder="Paste transcript here..."
        rows={14}
        value={transcript}
        onChange={(e) => setTranscript(e.target.value)}
        disabled={loading}
      />
      <button onClick={handleUpload} disabled={loading || !title.trim() || !transcript.trim()}>
        {loading ? (
          <span className="spinner-wrap">
            <span className="spinner" /> Processing...
          </span>
        ) : (
          "Upload"
        )}
      </button>
      {result && (
        <div className="success-msg">
          Uploaded! {result.chunk_count} chunks, {result.action_item_count} action items extracted.
        </div>
      )}
      {error && <div className="error-msg">{error}</div>}
    </div>
  );
}
