import { useEffect, useState } from "react";

import {
  getDatabaseHealth,
  getLlmHealth,
  getSystemHealth,
  getSystemOverview,
} from "../services/api/health";

import type {
  DatabaseHealth,
  LLMHealth,
  SystemHealth,
  SystemOverview,
} from "../types/api";

export const REFRESH_INTERVAL_MS = 20000;

export interface HealthErrors {
  backend: string | null;
  database: string | null;
  llm: string | null;
  overview: string | null;
}

export interface SystemHealthState {
  backend: SystemHealth | null;
  database: DatabaseHealth | null;
  llm: LLMHealth | null;
  overview: SystemOverview | null;
  errors: HealthErrors;
  loading: boolean;
  lastCheckedAt: Date | null;
  apiLatencyMs: number | null;
}

const initialState: SystemHealthState = {
  backend: null,
  database: null,
  llm: null,
  overview: null,
  errors: {
    backend: null,
    database: null,
    llm: null,
    overview: null,
  },
  loading: true,
  lastCheckedAt: null,
  apiLatencyMs: null,
};

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Request failed";
}

function valueOrNull<T>(result: PromiseSettledResult<T>): T | null {
  return result.status === "fulfilled" ? result.value : null;
}

function errorOrNull<T>(result: PromiseSettledResult<T>): string | null {
  return result.status === "rejected"
    ? errorMessage(result.reason)
    : null;
}

export function useSystemHealth() {
  const [health, setHealth] = useState<SystemHealthState>(initialState);

  useEffect(() => {
    let cancelled = false;
    let timeoutId: number | undefined;

    async function loadHealth() {
      const startedAt = performance.now();

      const [backend, database, llm, overview] = await Promise.allSettled([
        getSystemHealth(),
        getDatabaseHealth(),
        getLlmHealth(),
        getSystemOverview(),
      ]);

      if (cancelled) {
        return;
      }

      setHealth({
        backend: valueOrNull(backend),
        database: valueOrNull(database),
        llm: valueOrNull(llm),
        overview: valueOrNull(overview),
        errors: {
          backend: errorOrNull(backend),
          database: errorOrNull(database),
          llm: errorOrNull(llm),
          overview: errorOrNull(overview),
        },
        loading: false,
        lastCheckedAt: new Date(),
        apiLatencyMs: Math.round(performance.now() - startedAt),
      });

      timeoutId = window.setTimeout(loadHealth, REFRESH_INTERVAL_MS);
    }

    loadHealth();

    return () => {
      cancelled = true;

      if (timeoutId !== undefined) {
        window.clearTimeout(timeoutId);
      }
    };
  }, []);

  return health;
}
