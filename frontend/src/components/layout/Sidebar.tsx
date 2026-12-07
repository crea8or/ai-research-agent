import { NavLink } from "react-router-dom";

export function Sidebar() {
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
      </nav>
    </aside>
  );
}
