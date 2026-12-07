import { useEffect, useState } from "react";

import {
  getSystemHealth,
  getDatabaseHealth,
} from "../services/api/health";

import type { DatabaseHealth, SystemHealth } from "../types/api";

interface HealthState {
  application: SystemHealth | null;
  database: DatabaseHealth | null;
  loading: boolean;
  error: string | null;
}

export function useSystemHealth() {
  const [health, setHealth] = useState<HealthState>({
    application: null,
    database: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let cancelled = false;

    async function loadHealth() {
      try {
        const [application, database] = await Promise.all([
          getSystemHealth(),
          getDatabaseHealth(),
        ]);

        if (!cancelled) {
          setHealth({
            application,
            database,
            loading: false,
            error: null,
          });
        }
      } catch {
        if (!cancelled) {
          setHealth({
            application: null,
            database: null,
            loading: false,
            error: "Unable to connect to backend services.",
          });
        }
      }
    }

    loadHealth();

    return () => {
      cancelled = true;
    };
  }, []);

  return health;
}