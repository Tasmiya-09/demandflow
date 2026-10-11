import { useState } from "react";
import Filters from "./components/Filters";
import PipelineStatusBadge from "./components/PipelineStatusBadge";
import SalesTable from "./components/SalesTable";
import UnitsByRegionChart from "./components/UnitsByRegionChart";

function App() {
  const [region, setRegion] = useState("");
  const [product, setProduct] = useState("");

  const productLabel = product || "all products";
  const regionLabel = region || "all regions";

  return (
    <div style={{ padding: 24, fontFamily: "sans-serif" }}>
      <h1>DemandFlow</h1>
      <PipelineStatusBadge />

      <Filters
        region={region}
        product={product}
        onRegionChange={setRegion}
        onProductChange={setProduct}
      />

      <h2>Units by region · {productLabel}</h2>
      <UnitsByRegionChart product={product || undefined} />

      <h2 style={{ marginTop: 32 }}>
        Latest sales · {regionLabel} · {productLabel}
      </h2>
      <SalesTable region={region || undefined} product={product || undefined} />
    </div>
  );
}

export default App;