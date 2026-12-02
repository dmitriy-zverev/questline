import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import * as api from "../api/client";
import { messages } from "../messages";
import type { User } from "../api/client";

type AuthState =
  | { status: "loading" }
  | { status: "anonymous"; notice?: string }
  | { status: "authenticated"; user: User };

type AuthContextValue = {
  state: AuthState;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<AuthState>({ status: "loading" });

  useEffect(() => {
    // The cookie is the only thing that survives a reload; exchange it once.
    let cancelled = false;
    void api.restoreSession().then((user) => {
      if (cancelled) {
        return;
      }
      setState(user ? { status: "authenticated", user } : { status: "anonymous" });
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    // A failed refresh anywhere in the app lands here, not in a random screen.
    api.onAuthLost(() => setState({ status: "anonymous", notice: messages.login.errors.sessionEnded }));
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    const user = await api.login({ email, password });
    setState({ status: "authenticated", user });
  }, []);

  const signUp = useCallback(async (email: string, password: string) => {
    const user = await api.register({ email, password });
    setState({ status: "authenticated", user });
  }, []);

  const signOut = useCallback(async () => {
    await api.logout();
    setState({ status: "anonymous" });
  }, []);

  const value = useMemo(
    () => ({ state, signIn, signUp, signOut }),
    [state, signIn, signUp, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (context === null) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
