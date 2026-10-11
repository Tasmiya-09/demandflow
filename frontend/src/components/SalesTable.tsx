import { useEffect, useState, type CSSProperties } from "react";
import { fetchSales, type Sale } from "../api";

interface Props {
  region?: string;
  product?: string;
}

const cellStyle: CSSProperties = {
  padding: "8px 12px",
  borderBottom: "1px solid #444",
  textAlign: "left",
};

export default function SalesTable({ region, product }: Props) {
  const [rows, setRows] = useState<Sale[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setError(null);

    fetchSales({ region, product, limit: 20 })
      .then((data) => {
        if (!cancelled) setRows(data);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });

    return () => {
      cancelled = true;
    };
  }, [region, product]);

  if (error) return <p>Could not load sales ({error})</p>;
  if (!rows) return <p>Loading sales…</p>;
  if (rows.length === 0) return <p>No sales match these filters.</p>;

  return (
    <div style={{ overflowX: "auto" }}>
      <table style={{ borderCollapse: "collapse", width: "100%" }}>
        <thead>
          <tr>
            <th style={cellStyle}>Date</th>
            <th style={cellStyle}>Region</th>
            <th style={cellStyle}>Product</th>
            <th style={{ ...cellStyle, textAlign: "right" }}>Units</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((s) => (
            <tr key={s.id}>
              <td style={cellStyle}>{s.sale_date}</td>
              <td style={cellStyle}>{s.region}</td>
              <td style={cellStyle}>{s.product}</td>
              <td style={{ ...cellStyle, textAlign: "right" }}>
                {s.units_sold.toLocaleString()}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}