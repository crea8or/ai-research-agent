import { useCallback, useEffect, useRef, useState } from "react";

import { AuthContext, type SessionState } from "./authContext";
import { logout, refreshSession } from "./authService";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [sessionState, setSessionState] = useState<SessionState>("loading");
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
        sessionState,
        sessionError,
        retrySessionRestore,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
