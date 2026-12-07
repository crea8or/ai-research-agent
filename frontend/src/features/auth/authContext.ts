import { createContext, useContext } from "react";

interface AuthContextValue {
  accessToken: string | null;
  signIn: (accessToken: string) => void;
  signOut: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within the application auth context");
  }
  return context;
}
