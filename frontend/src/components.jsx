// Component dùng chung
export const Card = ({ title, children }) => (
  <section className="card">{title && <h3>{title}</h3>}{children}</section>
);

export const Metric = ({ label, value, sub }) => (
  <div className="metric"><span>{label}</span><b>{value}</b>{sub && <small>{sub}</small>}</div>
);

export function Status({ state }) {
  if (state.loading) return <p className="muted">Đang tải...</p>;
  if (state.error) return <p className="error">⚠ {state.error.message}</p>;
  return null;
}

export function Table({ rows }) {
  if (!rows?.length) return <p className="muted">Không có dữ liệu.</p>;
  const cols = Object.keys(rows[0]);
  const fmt = (v) => (typeof v === "number" && !Number.isInteger(v) ? v.toFixed(3) : v ?? "–");
  return (
    <div className="table-wrap"><table>
      <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i}>{cols.map((c) => <td key={c}>{fmt(r[c])}</td>)}</tr>)}</tbody>
    </table></div>
  );
}
