import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchUnitsByRegion, type RegionTotal } from "../api";

interface Props {
  product?: string;
}

export default function UnitsByRegionChart({ product }: Props) {
  const [data, setData] = useState<RegionTotal[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setError(null);

    fetchUnitsByRegion(product)
      .then((rows) => {
        if (!cancelled) setData(rows);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });

    return () => {
      cancelled = true;
    };
  }, [product]);

  if (error) return <p>Could not load chart ({error})</p>;
  if (!data) return <p>Loading chart…</p>;
  if (data.length === 0) return <p>No data for this selection.</p>;

  return (
    <div style={{ width: "100%", height: 320 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="region" />
          <YAxis />
          <Tooltip />
          <Bar dataKey="total_units" fill="#3b82f6" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}