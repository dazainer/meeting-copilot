import type { SearchResult } from "../api";

function highlightTerms(text: string, query: string) {
  const terms = query
    .toLowerCase()
    .split(/\s+/)
    .filter((t) => t.length > 2);
  if (!terms.length) return text;

  const pattern = new RegExp(`(${terms.map(escapeRegex).join("|")})`, "gi");
  const parts = text.split(pattern);

  return parts.map((part, i) =>
    terms.some((t) => part.toLowerCase() === t) ? (
      <mark key={i}>{part}</mark>
    ) : (
      part
    )
  );
}

function escapeRegex(s: string) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

export default function SearchResults({
  results,
  query,
}: {
  results: SearchResult[];
  query: string;
}) {
  if (!results.length) {
    return <p className="muted">No results found.</p>;
  }

  return (
    <div className="search-results">
      {results.map((r) => (
        <div key={r.chunk_id} className="result-card">
          <div className="result-header">
            <span className="result-meeting">{r.meeting_title}</span>
            <span className="result-score">
              {(r.similarity * 100).toFixed(1)}% match
            </span>
          </div>
          <p className="result-text">{highlightTerms(r.content, query)}</p>
        </div>
      ))}
    </div>
  );
}
