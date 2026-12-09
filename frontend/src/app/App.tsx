import { RouterProvider } from "react-router-dom";

import { AuthProvider } from "../features/auth/AuthProvider";
import { SessionGate } from "../features/auth/SessionGate";
import { router } from "./router";

export default function App() {
  return (
    <AuthProvider>
      <SessionGate>
        <RouterProvider router={router} />
      </SessionGate>
    </AuthProvider>
  );
}
