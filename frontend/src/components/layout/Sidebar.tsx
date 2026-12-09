import { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../../features/auth/authContext";

export function Sidebar() {
  const navigate = useNavigate();
  const { accessToken, signOut } = useAuth();
  const [signOutError, setSignOutError] = useState<string | null>(null);

  async function handleSignOut() {
    setSignOutError(null);

    try {
      await signOut();
      navigate("/login", { replace: true });
    } catch {
      setSignOutError("Unable to sign out. Please try again.");
    }
  }

  return (
    <aside className="w-64 shrink-0 border-r border-slate-200 bg-white p-5">
      <h2 className="mb-8 text-lg font-bold text-slate-900">
        AI Research Agent
      </h2>

      <nav className="space-y-2">
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `block rounded-lg px-3 py-2 text-sm ${
              isActive
                ? "bg-blue-50 font-semibold text-blue-700"
                : "text-slate-600 hover:bg-slate-50"
            }`
          }
        >
          Dashboard
        </NavLink>
        <NavLink
          to="/chat"
          className={({ isActive }) =>
            `block rounded-lg px-3 py-2 text-sm ${
              isActive
                ? "bg-blue-50 font-semibold text-blue-700"
                : "text-slate-600 hover:bg-slate-50"
            }`
          }
        >
          Chat
        </NavLink>
        {accessToken ? (
          <button
            className="block w-full rounded-lg px-3 py-2 text-left text-sm text-slate-600 hover:bg-slate-50"
            onClick={() => void handleSignOut()}
            type="button"
          >
            Sign Out
          </button>
        ) : (
          <NavLink
            to="/login"
            className={({ isActive }) =>
              `block rounded-lg px-3 py-2 text-sm ${
                isActive
                  ? "bg-blue-50 font-semibold text-blue-700"
                  : "text-slate-600 hover:bg-slate-50"
              }`
            }
          >
            Sign In
          </NavLink>
        )}
        {signOutError && (
          <p className="text-xs text-red-600" role="alert">
            {signOutError}
          </p>
        )}
      </nav>
    </aside>
  );
}
