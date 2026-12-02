import { useQuery } from "@tanstack/react-query";
import { Navigate, NavLink, Outlet, Route, Routes, useLocation } from "react-router-dom";

import { fetchHealth } from "./api/client";
import { useAuth } from "./auth/AuthProvider";
import { Button } from "./components/ui";
import { messages } from "./messages";
import { LoginScreen } from "./screens/LoginScreen";
import { TodayScreen } from "./screens/TodayScreen";
import { WeekScreen } from "./screens/WeekScreen";

function Splash() {
  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-md flex-col justify-center gap-3 px-5">
      <div className="h-3 w-24 animate-pulse rounded bg-neutral-800" />
      <div className="h-8 w-48 animate-pulse rounded bg-neutral-800" />
      <div className="mt-6 h-24 rounded-xl border border-neutral-800 bg-neutral-900/40" />
    </main>
  );
}

function LoginRoute() {
  const { state } = useAuth();
  if (state.status === "loading") {
    return <Splash />;
  }
  if (state.status === "authenticated") {
    return <Navigate to="/today" replace />;
  }
  return <LoginScreen />;
}

function ApiStatus() {
  const health = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => fetchHealth(signal),
    refetchInterval: 30_000,
    retry: false,
  });
  const up = health.isSuccess;
  return (
    <span className="flex items-center gap-2 text-xs text-neutral-500">
      <span
        className={`size-1.5 rounded-full ${up ? "bg-emerald-400" : health.isPending ? "bg-amber-400" : "bg-rose-400"}`}
        aria-hidden="true"
      />
      {up
        ? messages.shell.api.up
        : health.isPending
          ? messages.shell.api.pending
          : messages.shell.api.down}
    </span>
  );
}

function AppShell() {
  const { state, signOut } = useAuth();
  const user = state.status === "authenticated" ? state.user : null;

  return (
    <div className="mx-auto grid min-h-dvh w-full max-w-4xl grid-cols-1 md:grid-cols-[220px_1fr]">
      <aside className="hidden border-r border-neutral-900 p-5 md:flex md:flex-col md:gap-6">
        <div>
          <p className="text-[10px] font-medium uppercase tracking-[0.2em] text-neutral-600">
            {messages.app.kicker}
          </p>
          <p className="text-lg font-semibold tracking-tight text-neutral-100">{messages.app.name}</p>
        </div>

        <nav className="flex flex-col gap-1 text-sm" aria-label="main">
          <NavLink
            to="/today"
            className={({ isActive }) =>
              `rounded-lg px-3 py-2 ${isActive ? "bg-neutral-900 text-neutral-100" : "text-neutral-400 hover:text-neutral-200"}`
            }
          >
            {messages.shell.nav.today}
          </NavLink>
          <span
            aria-disabled="true"
            title={messages.shell.weekTooltip}
            className="flex items-center justify-between rounded-lg px-3 py-2 text-neutral-600"
          >
            {messages.shell.nav.week}{" "}
            <span className="text-[10px] uppercase tracking-wide">{messages.shell.nav.soon}</span>
          </span>
        </nav>

        <div className="mt-auto flex flex-col gap-3 border-t border-neutral-900 pt-4">
          <span className="truncate font-mono text-xs text-neutral-500">{user?.email}</span>
          <ApiStatus />
          <Button variant="ghost" onClick={() => void signOut()} className="w-full">
            {messages.shell.signOut}
          </Button>
        </div>
      </aside>

      <div className="flex min-h-dvh flex-col">
        <header className="flex items-center justify-between gap-3 border-b border-neutral-900 px-5 py-3 md:hidden">
          <span className="text-sm font-semibold tracking-tight text-neutral-100">
            {messages.app.name}
          </span>
          <button
            type="button"
            onClick={() => void signOut()}
            className="min-h-11 rounded-lg px-3 text-sm text-neutral-400 hover:text-neutral-200"
          >
            {messages.shell.signOut}
          </button>
        </header>

        <main className="flex-1 px-5 py-6 pb-24 md:pb-6">
          <Outlet />
        </main>

        <nav
          aria-label="main"
          className="fixed inset-x-0 bottom-0 flex border-t border-neutral-900 bg-neutral-950/90 backdrop-blur md:hidden"
        >
          <NavLink
            to="/today"
            className={({ isActive }) =>
              `min-h-14 flex-1 text-center text-sm leading-[3.5rem] ${isActive ? "text-emerald-400" : "text-neutral-500"}`
            }
          >
            {messages.shell.nav.today}
          </NavLink>
          <span
            aria-disabled="true"
            className="min-h-14 flex-1 text-center text-sm leading-[3.5rem] text-neutral-700"
          >
            {messages.shell.nav.week}
          </span>
        </nav>
      </div>
    </div>
  );
}

function ProtectedRoute() {
  const { state } = useAuth();
  const location = useLocation();

  if (state.status === "loading") {
    return <Splash />;
  }
  if (state.status === "anonymous") {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  return <AppShell />;
}

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginRoute />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/today" element={<TodayScreen />} />
        <Route path="/week" element={<WeekScreen />} />
      </Route>
      <Route path="*" element={<Navigate to="/today" replace />} />
    </Routes>
  );
}
