import { useState } from "react";
import { RouterProvider } from "react-router-dom";

import { AuthContext } from "../features/auth/authContext";
import { router } from "./router";

export default function App() {
  const [accessToken, setAccessToken] = useState<string | null>(null);

  return (
    <AuthContext.Provider
      value={{
        accessToken,
        signIn: setAccessToken,
        signOut: () => setAccessToken(null),
      }}
    >
      <RouterProvider router={router} />
    </AuthContext.Provider>
  );
}
