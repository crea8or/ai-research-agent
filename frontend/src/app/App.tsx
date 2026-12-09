import { useCallback, useEffect, useRef, useState } from "react";
import { RouterProvider } from "react-router-dom";

import { AuthContext } from "../features/auth/authContext";
import { logout, refreshSession } from "../features/auth/authService";
import { router } from "./router";

export default function App() {
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [sessionState, setSessionState] = useState<
    "loading" | "ready" | "error"
  >("loading");
  const [sessionError, setSessionError] = useState<string | null>(null);
  const refreshPromise = useRef<Promise<string | null> | null>(null);

  const refreshAccessToken = useCallback(() => {
    if (!refreshPromise.current) {
      refreshPromise.current = refreshSession()
        .then((session) => {
          const token = session?.access_token ?? null;
          setAccessToken(token);
          return token;
        })
        .finally(() => {
          refreshPromise.current = null;
        });
    }

    return refreshPromise.current;
  }, []);

  useEffect(() => {
    let active = true;

    refreshAccessToken()
      .then(() => {
        if (active) {
          setSessionState("ready");
        }
      })
      .catch(() => {
        if (active) {
          setSessionError(
            "Unable to restore your session. Check your connection and retry.",
          );
          setSessionState("error");
        }
      });

    return () => {
      active = false;
    };
  }, [refreshAccessToken]);

  const signIn = useCallback((token: string) => {
    setAccessToken(token);
  }, []);

  const signOut = useCallback(async () => {
    await logout();
    setAccessToken(null);
  }, []);

  const retrySessionRestore = useCallback(async () => {
    setSessionError(null);
    setSessionState("loading");

    try {
      await refreshAccessToken();
      setSessionState("ready");
    } catch {
      setSessionError(
        "Unable to restore your session. Check your connection and retry.",
      );
      setSessionState("error");
    }
  }, [refreshAccessToken]);

  return (
    <AuthContext.Provider
      value={{
        accessToken,
        signIn,
        signOut,
        refreshAccessToken,
      }}
    >
      {sessionState === "loading" && (
        <main className="p-6" role="status">
          Restoring your session...
        </main>
      )}
      {sessionState === "error" && (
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
      )}
      {sessionState === "ready" && <RouterProvider router={router} />}
    </AuthContext.Provider>
  );
}
