import PipelineStatusBadge from "./components/PipelineStatusBadge";
import UnitsByRegionChart from "./components/UnitsByRegionChart";

function App() {
  return (
    <div style={{ padding: 24, fontFamily: "sans-serif" }}>
      <h1>DemandFlow</h1>
      <PipelineStatusBadge />

      <h2 style={{ marginTop: 32 }}>Units by region</h2>
          <UnitsByRegionChart />
    </div>
  );
}

export default App;