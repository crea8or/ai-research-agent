import { Card } from "../../../components/ui/Card";
import { StatusBadge } from "../../../components/ui/StatusBadge";
import { useSystemHealth } from "../../../hooks/useSystemHealth";

export function SystemHealth() {
  const { application, database, loading, error } = useSystemHealth();

  if (loading) {
    return <p className="text-slate-500">Checking system health...</p>;
  }

  if (error) {
    return <p className="text-red-600">{error}</p>;
  }

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card title="Backend API">
        <StatusBadge healthy={application?.status === "healthy"} />
      </Card>

      <Card title="PostgreSQL Database">
        <StatusBadge healthy={database?.database === "connected"} />
      </Card>
    </div>
  );
}
