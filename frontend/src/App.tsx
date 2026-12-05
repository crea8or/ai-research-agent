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

    const checkSystemHealth = async () => {
      try {
        const [healthResult, dbResult] = await Promise.allSettled([
          fetch(`${apiUrl}/health`),
          fetch(`${apiUrl}/health/database`),
        ]);

        if (healthResult.status === "rejected" || !healthResult.value.ok) {
          throw new Error("Backend health check failed");
        }
        const healthData = await healthResult.value.json();

        let databaseStatus = "disconnected";
        if (dbResult.status === "fulfilled" && dbResult.value.ok) {
          const dbData = await dbResult.value.json();
          databaseStatus = dbData.database;
        }

        setHealth({
          status: healthData.status,
          database: databaseStatus,
        });
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "An unknown error occurred",
        );
      }
    };

    checkSystemHealth();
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
