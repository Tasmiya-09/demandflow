import { useState } from "react";
import AskPanel from "./components/AskPanel";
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
    <div className="page">
      <header className="header">
        <h1>DemandFlow</h1>
        <PipelineStatusBadge />
      </header>

      <AskPanel />

      <Filters
        region={region}
        product={product}
        onRegionChange={setRegion}
        onProductChange={setProduct}
      />

      <div className="grid">
        <section className="card">
          <h2>Units by region · {productLabel}</h2>
          <UnitsByRegionChart product={product || undefined} />
        </section>

        <section className="card">
          <h2>Latest sales · {regionLabel} · {productLabel}</h2>
          <SalesTable region={region || undefined} product={product || undefined} />
        </section>
      </div>
    </div>
  );
}

export default App;