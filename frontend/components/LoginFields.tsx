import type { LoginMode } from "@/lib/types";
import { Field } from "./Field";

export const LOGIN_MODES: { value: LoginMode; label: string; hint: string }[] = [
  {
    value: "before_test",
    label: "Log in first, then test the pages after login",
    hint: "The agent logs in on its own, then runs the scenario as a logged-in user.",
  },
  {
    value: "in_test",
    label: "Test the login itself",
    hint: "The generated test fills in the login form, so the scenario can check the login.",
  },
];

interface Props {
  mode: LoginMode;
  username: string;
  password: string;
  onMode: (mode: LoginMode) => void;
  onUsername: (value: string) => void;
  onPassword: (value: string) => void;
}

/** Login mode choice plus username and password (shown when "This app needs login" is on). */
export default function LoginFields({ mode, username, password, onMode, onUsername, onPassword }: Props) {
  return (
    <div className="mt-4 space-y-5">
      <fieldset>
        <legend className="text-sm font-medium">What should the test cover?</legend>
        <div className="mt-2 space-y-2">
          {LOGIN_MODES.map((m) => (
            <div key={m.value} className="flex gap-3">
              <input
                id={`login-${m.value}`} type="radio" name="login_mode" value={m.value}
                checked={mode === m.value} onChange={() => onMode(m.value)}
                aria-describedby={`login-${m.value}-hint`} className="mt-1 h-4 w-4 accent-ink"
              />
              <div>
                <label htmlFor={`login-${m.value}`} className="block cursor-pointer text-sm">{m.label}</label>
                <p id={`login-${m.value}-hint`} className="text-sm text-muted">{m.hint}</p>
              </div>
            </div>
          ))}
        </div>
      </fieldset>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          id="username" label="Username" required value={username}
          onChange={(e) => onUsername(e.target.value)} autoComplete="off"
        />
        <Field
          id="password" label="Password" type="password" required value={password}
          onChange={(e) => onPassword(e.target.value)} autoComplete="new-password"
        />
        <p className="text-sm text-muted sm:col-span-2">
          Used for this run only. Not saved, logged or sent to Claude.
        </p>
      </div>
    </div>
  );
}
