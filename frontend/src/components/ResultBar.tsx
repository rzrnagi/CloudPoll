interface Props {
  option: string;
  count: number;
  total: number;
}

export default function ResultBar({ option, count, total }: Props) {
  const pct = total > 0 ? ((count / total) * 100).toFixed(1) : "0.0";

  return (
    <div className="result-row">
      <div className="result-label">{option}</div>
      <div className="result-bar-wrap">
        <div
          className="result-bar"
          style={{ width: `${pct}%` }}
          role="progressbar"
          aria-valuenow={Number(pct)}
          aria-valuemin={0}
          aria-valuemax={100}
        />
      </div>
      <div className="result-stat">
        {count} ({pct}%)
      </div>
    </div>
  );
}
