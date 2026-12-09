import type { ReactNode } from "react";

import { useAuth } from "./authContext";

export function SessionGate({ children }: { children: ReactNode }) {
  const { sessionState, sessionError, retrySessionRestore } = useAuth();

  if (sessionState === "loading") {
    return (
      <main className="p-6" role="status">
        Restoring your session...
      </main>
    );
  }

  if (sessionState === "error") {
    return (
      <main className="space-y-3 p-6">
        <p role="alert">{sessionError}</p>
        <button
          className="rounded-lg bg-blue-600 px-4 py-2 text-white"
          onClick={() => void retrySessionRestore()}
          type="button"
        >
          Try again
        </button>
      </main>
    );
  }

  return children;
}
