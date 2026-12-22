import { useRef, useState, type FormEvent } from 'react';

import { LoaderCircle } from 'lucide-react';

import { FormError } from '@/components/form-error';
import { LogoMark } from '@/components/logo';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { PasswordInput } from '@/components/ui/password-input';
import { api } from '@/lib/api';
import { useSession } from '@/lib/session';

type Problems = { username?: string; password?: string };

function FieldError({ id, message }: { id: string; message?: string }) {
  return message ? (
    <p id={id} role="alert" className="text-xs leading-relaxed text-destructive">
      {message}
    </p>
  ) : null;
}

export function LoginPage() {
  const { signIn } = useSession();
  const [mode, setMode] = useState<'login' | 'signup'>('login');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [problems, setProblems] = useState<Problems>({});
  const usernameRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const signingUp = mode === 'signup';

  function validate(): Problems {
    const found: Problems = {};
    if (!username.trim()) {
      found.username = 'Enter your username.';
    } else if (signingUp && !/^[A-Za-z0-9_.-]{3,32}$/.test(username.trim())) {
      found.username = 'Use 3 to 32 letters, numbers, dots, dashes or underscores.';
    }
    if (!password) {
      found.password = 'Enter your password.';
    } else if (signingUp && password.length < 8) {
      found.password = 'Use at least 8 characters.';
    }
    return found;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }
    const found = validate();
    setProblems(found);
    setError(null);
    if (found.username || found.password) {
      (found.username ? usernameRef : passwordRef).current?.focus();
      return;
    }

    setBusy(true);
    try {
      signIn(await (signingUp ? api.signup : api.login)(username.trim(), password));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not log in.');
      setBusy(false);
      (signingUp ? usernameRef : passwordRef).current?.focus();
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex items-center gap-2.5">
          <LogoMark className="size-8" />
          <span className="text-sm font-semibold text-foreground">Auto Form</span>
        </div>
        <Card className="p-5">
          <h1 className="text-base font-semibold text-foreground">
            {signingUp ? 'Create your account' : 'Log in'}
          </h1>
          <form onSubmit={handleSubmit} className="mt-5 space-y-4" noValidate>
            <div className="space-y-1.5">
              <Label htmlFor="username">Username</Label>
              <Input
                ref={usernameRef}
                id="username"
                value={username}
                onChange={(event) => {
                  setUsername(event.target.value);
                  setProblems((current) => ({ ...current, username: undefined }));
                }}
                aria-invalid={Boolean(problems.username)}
                aria-describedby={problems.username ? 'username-error' : undefined}
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                maxLength={32}
                autoFocus
              />
              <FieldError id="username-error" message={problems.username} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="password">Password</Label>
              <PasswordInput
                ref={passwordRef}
                id="password"
                value={password}
                onChange={(event) => {
                  setPassword(event.target.value);
                  setProblems((current) => ({ ...current, password: undefined }));
                }}
                aria-invalid={Boolean(problems.password)}
                aria-describedby={
                  problems.password ? 'password-error' : signingUp ? 'password-hint' : undefined
                }
                autoComplete={signingUp ? 'new-password' : 'current-password'}
                maxLength={128}
              />
              <FieldError id="password-error" message={problems.password} />
              {signingUp && !problems.password && (
                <p id="password-hint" className="text-xs leading-relaxed text-muted-foreground">
                  At least 8 characters. There is no email reset, so keep it somewhere safe.
                </p>
              )}
            </div>
            <FormError message={error} />
            <Button type="submit" className="w-full" disabled={busy}>
              {busy && <LoaderCircle className="animate-spin" aria-hidden="true" />}
              {signingUp ? 'Create account' : 'Log in'}
            </Button>
          </form>
        </Card>
        <p className="mt-4 text-center text-[13px] text-muted-foreground">
          {signingUp ? 'Already have an account?' : 'New here?'}{' '}
          <button
            type="button"
            className="rounded font-medium text-foreground underline-offset-4 outline-none hover:underline focus-visible:ring-2 focus-visible:ring-ring/50"
            onClick={() => {
              setMode(signingUp ? 'login' : 'signup');
              setError(null);
              setProblems({});
              usernameRef.current?.focus();
            }}
          >
            {signingUp ? 'Log in' : 'Create an account'}
          </button>
        </p>
      </div>
    </main>
  );
}
