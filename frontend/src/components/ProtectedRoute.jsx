import { useEffect, useState } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";

import { getAccessToken, getCurrentUser } from "../lib/api";

export function ProtectedRoute() {
  const location = useLocation();
  const [status, setStatus] = useState(() =>
    getAccessToken() ? "checking" : "unauthenticated",
  );

  useEffect(() => {
    if (!getAccessToken()) {
      return;
    }
    let cancelled = false;
    getCurrentUser().then((me) => {
      if (!cancelled) {
        setStatus(me ? "authenticated" : "unauthenticated");
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  if (status === "checking") {
    return (
      <section className="mx-auto max-w-md py-16">
        <p
          role="status"
          className="border-[3px] border-black bg-white px-4 py-3 font-mono text-sm"
        >
          Checking your session...
        </p>
      </section>
    );
  }

  if (status === "unauthenticated") {
    return <Navigate to="/auth" replace state={{ from: location }} />;
  }

  return <Outlet />;
}
