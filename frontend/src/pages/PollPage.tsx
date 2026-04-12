import { useState, useEffect } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import Layout from "../components/Layout";
import { api, Poll } from "../api/client";

export default function PollPage() {
  const { pollId } = useParams<{ pollId: string }>();
  const navigate = useNavigate();

  const [poll, setPoll] = useState<Poll | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [voting, setVoting] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!pollId) return;
    api.getPoll(pollId)
      .then(setPoll)
      .catch(() => setError("Poll not found or has expired."))
      .finally(() => setLoading(false));
  }, [pollId]);

  async function handleVote(e: React.FormEvent) {
    e.preventDefault();
    if (selected === null || !pollId) return;
    setVoting(true);
    try {
      await api.castVote(pollId, selected);
      navigate(`/poll/${pollId}/results`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to cast vote.");
      setVoting(false);
    }
  }

  function copyLink() {
    navigator.clipboard.writeText(window.location.href).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  if (loading) return <Layout><div className="card"><p className="hint">Loading...</p></div></Layout>;
  if (error || !poll) return (
    <Layout>
      <div className="card center">
        <h1>Poll Not Found</h1>
        <p className="hint">{error || "This poll may have expired."}</p>
        <Link to="/" className="btn-primary" style={{ marginTop: "1rem", display: "inline-block" }}>
          Create a New Poll
        </Link>
      </div>
    </Layout>
  );

  return (
    <Layout>
      <div className="card">
        <h1>{poll.question}</h1>

        <form onSubmit={handleVote}>
          <div className="options-list">
            {poll.options.map((option, i) => (
              <label
                key={i}
                className={`option-label${selected === i ? " selected" : ""}`}
              >
                <input
                  type="radio"
                  name="option"
                  value={i}
                  checked={selected === i}
                  onChange={() => setSelected(i)}
                  required
                />
                <span className="option-text">{option}</span>
              </label>
            ))}
          </div>

          <button type="submit" className="btn-primary" disabled={voting || selected === null}>
            {voting ? "Submitting..." : "Cast Vote"}
          </button>
        </form>

        <div className="share-section">
          <p className="hint">Share this poll:</p>
          <div className="share-url">{window.location.href}</div>
          <button className="btn-secondary" onClick={copyLink}>
            {copied ? "Copied!" : "Copy Link"}
          </button>
        </div>
      </div>
    </Layout>
  );
}
