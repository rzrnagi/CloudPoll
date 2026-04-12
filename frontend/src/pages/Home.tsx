import { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import Layout from "../components/Layout";
import { api } from "../api/client";

export default function Home() {
  const navigate = useNavigate();
  const [question, setQuestion] = useState("");
  const [options, setOptions] = useState(["", ""]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const lastOptionRef = useRef<HTMLInputElement>(null);

  function addOption() {
    if (options.length >= 8) return;
    setOptions([...options, ""]);
    setTimeout(() => lastOptionRef.current?.focus(), 0);
  }

  function updateOption(index: number, value: string) {
    const next = [...options];
    next[index] = value;
    setOptions(next);
  }

  function removeOption(index: number) {
    if (options.length <= 2) return;
    setOptions(options.filter((_, i) => i !== index));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");

    const trimmedQuestion = question.trim();
    const trimmedOptions = options.map((o) => o.trim()).filter(Boolean);

    if (!trimmedQuestion) return setError("Please enter a question.");
    if (trimmedOptions.length < 2) return setError("Please provide at least 2 options.");

    setLoading(true);
    try {
      const { poll_id } = await api.createPoll(trimmedQuestion, trimmedOptions);
      navigate(`/poll/${poll_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Layout>
      <div className="card">
        <h1>Create a Poll</h1>
        <p className="subtitle">Share it. Vote. See results live.</p>

        {error && <div className="alert">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="question">Your Question</label>
            <input
              id="question"
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g. What's the best pizza topping?"
              maxLength={200}
              required
            />
          </div>

          <div className="form-group">
            <label>
              Options{" "}
              <span className="hint">(min 2, max 8)</span>
            </label>
            <div className="options-inputs">
              {options.map((opt, i) => (
                <div key={i} className="option-input-row">
                  <input
                    type="text"
                    value={opt}
                    onChange={(e) => updateOption(i, e.target.value)}
                    placeholder={`Option ${i + 1}`}
                    maxLength={100}
                    ref={i === options.length - 1 ? lastOptionRef : undefined}
                    required={i < 2}
                  />
                  {options.length > 2 && (
                    <button
                      type="button"
                      className="btn-remove"
                      onClick={() => removeOption(i)}
                      aria-label="Remove option"
                    >
                      &times;
                    </button>
                  )}
                </div>
              ))}
            </div>
            {options.length < 8 && (
              <button type="button" className="btn-secondary" onClick={addOption}>
                + Add Option
              </button>
            )}
          </div>

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? "Creating..." : "Create Poll"}
          </button>
        </form>
      </div>
    </Layout>
  );
}
