import { useState } from "react";
import { searchMeetings } from "../api";
import type { SearchResult } from "../api";
import SearchResults from "./SearchResults";

export default function SearchBar() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);

  async function handleSearch() {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const res = await searchMeetings(query);
      setResults(res.results);
      setSearched(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="panel">
      <h2>Semantic Search</h2>
      <div className="search-row">
        <input
          type="text"
          placeholder="Ask a question about your meetings..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSearch()}
          disabled={loading}
        />
        <button onClick={handleSearch} disabled={loading || !query.trim()}>
          {loading ? "Searching..." : "Search"}
        </button>
      </div>
      {searched && <SearchResults results={results} query={query} />}
    </div>
  );
}
