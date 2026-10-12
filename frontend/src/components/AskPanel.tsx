import { useState, type FormEvent } from "react";
import { askQuestion, type AskResponse } from "../api";

function formatCell(value: string | number | null) {
  if (value === null) return "—";
  if (typeof value === "number") return value.toLocaleString();
  return value;
}

export default function AskPanel() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (question.trim().length < 3 || loading) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await askQuestion(question.trim()));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card ask-card">
      <h2>Ask DemandFlow</h2>
      <form className="ask-form" onSubmit={handleSubmit}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Which region sold the most Model Y last quarter?"
          maxLength={300}
          aria-label="Question about sales data"
        />
        <button type="submit" disabled={loading || question.trim().length < 3}>
          {loading ? "Thinking…" : "Ask"}
        </button>
      </form>

      {error && <p className="ask-error">{error}</p>}

      {result && (
        <div className="ask-result">
          <p className="ask-meta">
            {result.row_count} row{result.row_count === 1 ? "" : "s"} in {result.elapsed_seconds}s
          </p>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  {result.columns.map((c) => (
                    <th key={c}>{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.rows.map((row, i) => (
                  <tr key={i}>
                    {row.map((cell, j) => (
                      <td key={j}>{formatCell(cell)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <details>
            <summary>Show SQL</summary>
            <pre>{result.sql}</pre>
          </details>
        </div>
      )}
    </section>
  );
}