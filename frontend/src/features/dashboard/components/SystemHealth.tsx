import { Card } from "../../../components/ui/Card";
import { StatusBadge } from "../../../components/ui/StatusBadge";
import { useSystemHealth, REFRESH_INTERVAL_MS } from "../../../hooks/useSystemHealth";

interface DetailRowProps {
  label: string;
  value: string;
}

function DetailRow({ label, value }: DetailRowProps) {
  return (
    <div className="flex items-center justify-between gap-4 text-sm">
      <span className="text-slate-500">{label}</span>
      <span className="text-right font-medium text-slate-900">{value}</span>
    </div>
  );
}

function UnavailableMessage({ error }: { error: string | null }) {
  return <p className="text-sm text-slate-500">{error ?? "Unavailable"}</p>;
}

function formatLatency(ms: number | null) {
  return ms === null ? "—" : `${ms.toFixed(1)} ms`;
}

function formatNumber(value: number) {
  return value.toLocaleString();
}

function formatUptime(totalSeconds: number) {
  const seconds = Math.floor(totalSeconds);
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const remainingSeconds = seconds % 60;

  if (days > 0) {
    return `${days}d ${hours}h ${minutes}m`;
  }

  if (hours > 0) {
    return `${hours}h ${minutes}m ${remainingSeconds}s`;
  }

  if (minutes > 0) {
    return `${minutes}m ${remainingSeconds}s`;
  }

  return `${remainingSeconds}s`;
}

function formatCheckedAt(date: Date | null) {
  return date ? date.toLocaleTimeString() : "—";
}

export function SystemHealth() {
  const {
    backend,
    database,
    llm,
    overview,
    errors,
    loading,
    lastCheckedAt,
    apiLatencyMs,
  } = useSystemHealth();

  if (loading) {
    return <p className="text-slate-500">Checking system health...</p>;
  }

  const metrics = overview?.llm_metrics;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
        <span>
          Auto-refreshes every {REFRESH_INTERVAL_MS / 1000} seconds · Last
          checked {formatCheckedAt(lastCheckedAt)}
        </span>

        <span>API response time: {formatLatency(apiLatencyMs)}</span>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Card title="Backend API">
          <div className="space-y-3">
            <StatusBadge healthy={backend?.status === "healthy"} />

            {errors.backend && (
              <p className="text-xs text-red-600">{errors.backend}</p>
            )}
          </div>
        </Card>

        <Card title="PostgreSQL Database">
          <div className="space-y-3">
            <StatusBadge healthy={database?.database === "connected"} />

            {database && (
              <div className="space-y-1.5">
                <DetailRow label="Connection" value={database.database} />
                <DetailRow
                  label="Latency"
                  value={formatLatency(database.latency_ms)}
                />
              </div>
            )}

            {errors.database && (
              <p className="text-xs text-red-600">{errors.database}</p>
            )}
          </div>
        </Card>

        <Card title="Ollama LLM">
          <div className="space-y-3">
            <StatusBadge healthy={llm?.status === "healthy"} />

            {llm && (
              <div className="space-y-1.5">
                <DetailRow label="Ollama" value={llm.ollama} />
                <DetailRow label="Model" value={llm.model} />
                <DetailRow
                  label="Model available"
                  value={llm.model_available ? "Yes" : "No"}
                />
                <DetailRow
                  label="Latency"
                  value={formatLatency(llm.latency_ms)}
                />
              </div>
            )}

            {llm?.ollama === "connected" && !llm.model_available && (
              <p className="text-xs text-amber-600">
                Ollama is reachable, but {llm.model} is not pulled.
              </p>
            )}

            {errors.llm && (
              <p className="text-xs text-red-600">{errors.llm}</p>
            )}
          </div>
        </Card>

        <Card title="Application">
          {overview ? (
            <div className="space-y-1.5">
              <DetailRow
                label="Status"
                value={overview.application.status}
              />
              <DetailRow
                label="Version"
                value={overview.application.version}
              />
              <DetailRow
                label="Environment"
                value={overview.application.environment}
              />
              <DetailRow
                label="Python"
                value={overview.application.python_version}
              />
              <DetailRow
                label="Uptime"
                value={formatUptime(overview.application.uptime_seconds)}
              />
            </div>
          ) : (
            <UnavailableMessage error={errors.overview} />
          )}
        </Card>

        <Card title="Data">
          {overview ? (
            <div className="space-y-1.5">
              <DetailRow
                label="Users"
                value={formatNumber(overview.counts.users)}
              />
              <DetailRow
                label="Conversations"
                value={formatNumber(overview.counts.conversations)}
              />
              <DetailRow
                label="Messages"
                value={formatNumber(overview.counts.messages)}
              />
              <DetailRow
                label="Memories"
                value={formatNumber(overview.counts.memories)}
              />
            </div>
          ) : (
            <UnavailableMessage error={errors.overview} />
          )}
        </Card>

        <Card title="Chat & LLM Activity">
          {metrics ? (
            <div className="space-y-1.5">
              <DetailRow
                label="Chat requests"
                value={formatNumber(metrics.chat_requests)}
              />
              <DetailRow
                label="Errors"
                value={formatNumber(metrics.chat_errors)}
              />
              <DetailRow
                label="Avg latency"
                value={formatLatency(metrics.average_latency_ms)}
              />
              <DetailRow
                label="Prompt tokens"
                value={formatNumber(metrics.prompt_tokens)}
              />
              <DetailRow
                label="Completion tokens"
                value={formatNumber(metrics.completion_tokens)}
              />
              <DetailRow
                label="Total tokens"
                value={formatNumber(metrics.total_tokens)}
              />
              <DetailRow
                label="Summarization failures"
                value={formatNumber(metrics.summarization_failures)}
              />
              <p className="pt-1 text-xs text-slate-400">
                In-memory counters since the backend started.
              </p>
            </div>
          ) : (
            <UnavailableMessage error={errors.overview} />
          )}
        </Card>
      </div>
    </div>
  );
}
