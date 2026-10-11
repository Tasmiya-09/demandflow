import PipelineStatusBadge from "./components/PipelineStatusBadge";

function App() {
  return (
    <div style={{ padding: 24, fontFamily: "sans-serif" }}>
      <h1>DemandFlow</h1>
      <PipelineStatusBadge />
    </div>
  );
}

export default App;