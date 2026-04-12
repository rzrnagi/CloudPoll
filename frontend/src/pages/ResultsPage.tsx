import { useState, useEffect, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import Layout from "../components/Layout";
import ResultBar from "../components/ResultBar";
import { api, PollResults } from "../api/client";

const REFRESH_INTERVAL_MS = 5000;

export default function ResultsPage() {
  const { pollId } = useParams<{ pollId: string }>();
  const [results, setResults] = useState<PollResults | null>(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const fetchResults = useCallback(() => {
    if (!pollId) return;
    api.getResults(pollId)
      .then(setResults)
      .catch(() => setError("Could not load results."));
  }, [pollId]);

  useEffect(() => {
    fetchResults();
    const interval = setInterval(fetchResults, REFRESH_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [fetchResults]);

  function copyLink() {
    const url = window.location.href.replace("/results", "");
    navigator.clipboard.writeText(url).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  if (error) return (
    <Layout>
      <div className="card center">
        <h1>Error</h1>
        <p className="hint">{error}</p>
        <Link to="/" className="btn-primary" style={{ marginTop: "1rem", display: "inline-block" }}>
          Home
        </Link>
      </div>
    </Layout>
  );

  if (!results) return <Layout><div className="card"><p className="hint">Loading results...</p></div></Layout>;

  return (
    <Layout>
      <div className="card">
        <h1>{results.question}</h1>
        <p className="hint">
          {results.total} vote{results.total !== 1 ? "s" : ""} &bull; live updates every 5s
        </p>

        <div className="results-container">
          {results.options.map((option, i) => (
            <ResultBar
              key={i}
              option={option}
              count={results.counts[i] ?? 0}
              total={results.total}
            />
          ))}
        </div>

        {(results.flagged_votes ?? 0) > 0 && (
          <p className="hint flagged-note">
            {results.flagged_votes} duplicate vote(s) were automatically removed.
          </p>
        )}

        <div className="actions">
          <Link to={`/poll/${pollId}`} className="btn-secondary">
            Vote Again
          </Link>
          <button className="btn-secondary" onClick={copyLink}>
            {copied ? "Copied!" : "Share Poll"}
          </button>
          <Link to="/" className="btn-primary">
            New Poll
          </Link>
        </div>
      </div>
    </Layout>
  );
}
