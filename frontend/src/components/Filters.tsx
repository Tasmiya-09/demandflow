import { useEffect, useState } from "react";
import { fetchFilterOptions, type FilterOptions } from "../api";

interface Props {
  region: string;
  product: string;
  onRegionChange: (value: string) => void;
  onProductChange: (value: string) => void;
}

export default function Filters({ region, product, onRegionChange, onProductChange }: Props) {
  const [options, setOptions] = useState<FilterOptions | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchFilterOptions()
      .then(setOptions)
      .catch((err: Error) => setError(err.message));
  }, []);

  if (error) return <p>Could not load filters ({error})</p>;
  if (!options) return <p>Loading filters…</p>;

  return (
    <div style={{ display: "flex", gap: 16, margin: "24px 0" }}>
      <label>
        Region{" "}
        <select value={region} onChange={(e) => onRegionChange(e.target.value)}>
          <option value="">All regions</option>
          {options.regions.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      </label>

      <label>
        Product{" "}
        <select value={product} onChange={(e) => onProductChange(e.target.value)}>
          <option value="">All products</option>
          {options.products.map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
      </label>
    </div>
  );
}