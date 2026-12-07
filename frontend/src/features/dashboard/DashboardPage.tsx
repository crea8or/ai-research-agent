import { SystemHealth } from "./components/SystemHealth";

export function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>

        <p className="mt-1 text-sm text-slate-500">
          Monitor your AI Research Agent application.
        </p>
      </div>

      <SystemHealth />
    </div>
  );
}
