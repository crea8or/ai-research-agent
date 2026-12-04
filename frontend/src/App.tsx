import { useEffect, useState } from "react";

interface HealthResponse {
  status: string;
  database: string;
}

function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const apiUrl = import.meta.env.VITE_API_BASE_URL;

    fetch(`${apiUrl}/health`)
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend health check failed");
        }
        return response.json();
      })
      .then(setHealth)
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <main style={{ padding: "40px", fontFamily: "Arial" }}>
      <h1>AI Research & Execution Agent</h1>
      <p>Application foundation is running.</p>

      <h2>System Health</h2>

      {health && (
        <div>
          <p>Backend: {health.status}</p>
          <p>Database: {health.database}</p>
        </div>
      )}

      {error && <p>Error: {error}</p>}
    </main>
  );
}

export default App;