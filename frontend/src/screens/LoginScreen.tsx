import { useState } from "react";

import { ApiError } from "../api/client";
import { useAuth } from "../auth/AuthProvider";
import { Button, Card, Input } from "../components/ui";
import { messages } from "../messages";

type Mode = "signin" | "signup";

const MIN_PASSWORD = 8;

function messageFor(error: unknown, mode: Mode): string {
  if (error instanceof ApiError) {
    if (error.status === 409) {
      return messages.login.errors.emailTaken;
    }
    if (error.status === 401) {
      return messages.login.errors.wrongCredentials;
    }
    if (error.status === 422) {
      return messages.login.errors.invalidInput;
    }
    return messages.login.errors.refused(error.status);
  }
  return mode === "signup" ? messages.login.errors.networkSignup : messages.login.errors.networkSignin;
}

export function LoginScreen() {
  const { state, signIn, signUp } = useAuth();
  const [mode, setMode] = useState<Mode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const notice = state.status === "anonymous" ? state.notice : undefined;

  async function submit() {
    setError(null);

    // Client-side guard: the API rejects short passwords too, but a round trip
    // to learn what the field already knows is a bad trade.
    if (mode === "signup" && password.length < MIN_PASSWORD) {
      setError(messages.login.errors.tooShort(MIN_PASSWORD));
      return;
    }

    setPending(true);
    try {
      if (mode === "signup") {
        await signUp(email.trim(), password);
      } else {
        await signIn(email.trim(), password);
      }
    } catch (caught) {
      setError(messageFor(caught, mode));
    } finally {
      setPending(false);
    }
  }

  function switchMode() {
    setMode(mode === "signin" ? "signup" : "signin");
    setError(null);
  }

  const isSignup = mode === "signup";

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-md flex-col justify-center gap-6 px-5 py-12">
      <header>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-neutral-500">
          {messages.app.kicker}
        </p>
        <h1 className="mt-1 text-3xl font-semibold tracking-tight text-neutral-100">
          {messages.app.name}
        </h1>
        <p className="mt-2 text-sm text-neutral-400">
          {isSignup ? messages.login.subtitle.signup : messages.login.subtitle.signin}
        </p>
      </header>

      {notice !== undefined && (
        <p role="status" className="rounded-lg bg-neutral-900 px-4 py-3 text-sm text-neutral-300">
          {notice}
        </p>
      )}

      <Card>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            void submit();
          }}
          noValidate
        >
          <Input
            label={messages.login.emailLabel}
            name="email"
            type="email"
            autoComplete="email"
            inputMode="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          <Input
            label={messages.login.passwordLabel}
            name="password"
            type="password"
            autoComplete={isSignup ? "new-password" : "current-password"}
            required
            minLength={isSignup ? MIN_PASSWORD : undefined}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            hint={isSignup ? messages.login.passwordHint(MIN_PASSWORD) : undefined}
          />

          {error !== null && (
            <p role="alert" className="text-sm text-rose-300">
              {error}
            </p>
          )}

          <Button type="submit" disabled={pending}>
            {pending
              ? messages.login.submit.pending
              : isSignup
                ? messages.login.submit.signup
                : messages.login.submit.signin}
          </Button>
        </form>
      </Card>

      <p className="text-center text-sm text-neutral-400">
        {isSignup ? messages.login.switchPrompt.signup : messages.login.switchPrompt.signin}{" "}
        <button
          type="button"
          onClick={switchMode}
          className="font-medium text-emerald-400 underline-offset-4 hover:underline"
        >
          {isSignup ? messages.login.switchAction.signup : messages.login.switchAction.signin}
        </button>
      </p>
    </main>
  );
}
