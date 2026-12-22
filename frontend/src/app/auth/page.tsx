"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { apiFetch, User } from "@/lib/api";
import { setSession } from "@/lib/auth-storage";
import { MiraLogo } from "@/components/MiraLogo";
import { clientPath, trainerPath } from "@/lib/routes";

type Mode = "login" | "register";
type Role = "trainer" | "client";

function parseRole(value: string | null): Role {
  return value === "trainer" ? "trainer" : "client";
}

function parseMode(value: string | null): Mode {
  return value === "register" ? "register" : "login";
}

function AuthPageContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [mode, setMode] = useState<Mode>(() => parseMode(searchParams.get("mode")));
  const [role, setRole] = useState<Role>(() => parseRole(searchParams.get("role")));
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [trainerEmail, setTrainerEmail] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [pendingToken, setPendingToken] = useState<string | null>(null);
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const nextMode = parseMode(searchParams.get("mode"));
    const nextRole = parseRole(searchParams.get("role"));
    setMode(nextMode);
    setRole(nextRole);
  }, [searchParams]);

  function setAuthIntent(nextMode: Mode, nextRole: Role) {
    setMode(nextMode);
    setRole(nextRole);
    setError(null);
    router.replace(`/auth?mode=${nextMode}&role=${nextRole}`, { scroll: false });
  }

  const title =
    mode === "login"
      ? role === "trainer"
        ? "Log in as trainer"
        : "Log in as client"
      : role === "trainer"
        ? "Register as trainer"
        : "Register as client";

  const subtitle =
    mode === "register" && role === "client"
      ? "Use your coach's email and invite code. You'll set up your profile next, then chat with Mira."
      : mode === "register" && role === "trainer"
        ? "Create your coach account first, then share your invite code with clients."
        : role === "trainer"
          ? "Manage clients, plans, and modification requests."
          : "Continue to Mira AI chat and your training plan.";

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      if (mode === "register") {
        const res = await apiFetch<{ access_token: string; csrf_token: string }>("/api/v1/auth/register", {
          method: "POST",
          body: {
            email,
            password,
            display_name: displayName,
            role,
            trainer_email: role === "client" ? trainerEmail : null,
            invite_code: role === "client" ? inviteCode : null,
          },
        });
        const me = await apiFetch<User>("/api/v1/auth/me", { token: res.access_token });
        if (me.role !== role) {
          setError("Registration succeeded but role mismatch. Contact support.");
          return;
        }
        setSession(res.access_token, me.display_name, me.role, me.public_id, res.csrf_token);
        router.push(me.role === "trainer" ? trainerPath(me.public_id) : clientPath(me.public_id, "onboarding"));
        return;
      }

      const res = await apiFetch<{ access_token: string; must_change_password?: boolean; csrf_token: string }>(
        "/api/v1/auth/login",
        {
          method: "POST",
          body: { email, password },
        },
      );
      if (res.must_change_password) {
        setPendingToken(res.access_token);
        setSession(res.access_token, email, role, undefined, res.csrf_token);
        setError(null);
        return;
      }
      const me = await apiFetch<User>("/api/v1/auth/me", { token: res.access_token });
      if (me.role !== role) {
        const actual = me.role === "trainer" ? "trainer" : "client";
        setError(
          `This account is registered as a ${actual}. Switch to "${mode === "login" ? "Log in" : "Register"} as ${actual}" above.`
        );
        return;
      }
      setSession(res.access_token, me.display_name, me.role, me.public_id, res.csrf_token);
      router.push(me.role === "trainer" ? trainerPath(me.public_id) : clientPath(me.public_id));
    } catch (err) {
      const message = err instanceof Error ? err.message : "Something went wrong";
      setError(
        message.includes("trainer_registration_closed")
          ? "Trainer registration is closed on this environment. Contact the MIRA team for access."
          : message,
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-dvh overflow-x-hidden overflow-y-auto overscroll-y-contain bg-[#030508] text-zinc-100 [-webkit-overflow-scrolling:touch]">
      <div className="safe-px safe-pb mx-auto max-w-lg px-4 py-8 md:py-12">
        <Link href="/" className="text-sm text-zinc-500 hover:text-zinc-300">
          ← Back to Mira AI
        </Link>

        <div className="mt-6">
          <MiraLogo height={44} priority />
        </div>

        <h1 className="mt-4 text-2xl font-semibold tracking-tight sm:text-3xl">{title}</h1>
        <p className="mt-2 text-sm text-zinc-400">{subtitle}</p>

        <div className="mt-6 grid grid-cols-2 gap-2 rounded-xl bg-white/[0.04] p-1 ring-1 ring-white/10">
          <button
            type="button"
            onClick={() => setAuthIntent("login", role)}
            className={`rounded-lg py-2 text-sm font-medium transition ${
              mode === "login" ? "bg-emerald-500 text-black" : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            Log in
          </button>
          <button
            type="button"
            onClick={() => setAuthIntent("register", role)}
            className={`rounded-lg py-2 text-sm font-medium transition ${
              mode === "register" ? "bg-emerald-500 text-black" : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            Register
          </button>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-3">
          <RoleCard
            active={role === "trainer"}
            onClick={() => setAuthIntent(mode, "trainer")}
            label="Trainer"
            hint="Coach dashboard"
          />
          <RoleCard
            active={role === "client"}
            onClick={() => setAuthIntent(mode, "client")}
            label="Client"
            hint="Mira AI chat"
          />
        </div>

        {pendingToken ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void (async () => {
                setLoading(true);
                setError(null);
                try {
                  const changed = await apiFetch<{ access_token: string; csrf_token: string }>("/api/v1/auth/change-password", {
                    method: "POST",
                    token: pendingToken,
                    body: { current_password: password, new_password: newPassword },
                  });
                  const me = await apiFetch<User>("/api/v1/auth/me", { token: changed.access_token });
                  setSession(changed.access_token, me.display_name, me.role, me.public_id, changed.csrf_token);
                  router.push(me.role === "trainer" ? trainerPath(me.public_id) : clientPath(me.public_id));
                } catch (err) {
                  setError(err instanceof Error ? err.message : "Could not update password");
                } finally {
                  setLoading(false);
                }
              })();
            }}
            className="mt-8 space-y-4 rounded-2xl border border-white/10 bg-white/[0.03] p-6"
          >
            <p className="text-sm text-zinc-400">Set a new password before continuing.</p>
            <input
              required
              type="password"
              minLength={10}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password"
              className="field-input mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 outline-none ring-emerald-500/40 focus:ring-2"
            />
            {error ? <p className="text-sm text-rose-400">{error}</p> : null}
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-emerald-500 py-2.5 font-semibold text-black hover:bg-emerald-400 disabled:opacity-60"
            >
              Update password
            </button>
          </form>
        ) : (
        <form onSubmit={onSubmit} className="mt-8 space-y-4 rounded-2xl border border-white/10 bg-white/[0.03] p-6">
          {mode === "register" ? (
            <>
              <label className="block text-sm">
                <span className="text-zinc-400">Display name</span>
                <input
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder={role === "trainer" ? "Coach Morgan" : "Alex Rivera"}
                  className="field-input mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 outline-none ring-emerald-500/40 focus:ring-2"
                />
              </label>
              {role === "client" ? (
                <label className="block text-sm">
                  <span className="text-zinc-400">Your trainer&apos;s email</span>
                  <input
                    type="email"
                    required
                    value={trainerEmail}
                    onChange={(e) => setTrainerEmail(e.target.value)}
                    placeholder="coach@yourstudio.com"
                    className="field-input mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 outline-none ring-emerald-500/40 focus:ring-2"
                  />
                  <span className="mt-1 block text-xs text-zinc-500">Must match an existing trainer account.</span>
                </label>
              ) : null}
              {role === "client" ? (
                <label className="block text-sm">
                  <span className="text-zinc-400">Trainer invite code</span>
                  <input
                    required
                    value={inviteCode}
                    onChange={(e) => setInviteCode(e.target.value)}
                    placeholder="Invite code from your trainer"
                    className="field-input mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 outline-none ring-emerald-500/40 focus:ring-2"
                  />
                </label>
              ) : null}
            </>
          ) : null}
          <label className="block text-sm">
            <span className="text-zinc-400">Email</span>
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="field-input mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 outline-none ring-emerald-500/40 focus:ring-2"
            />
          </label>
          <label className="block text-sm">
            <span className="text-zinc-400">Password</span>
            <input
              required
              type="password"
              minLength={mode === "register" ? 10 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="field-input mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 outline-none ring-emerald-500/40 focus:ring-2"
            />
          </label>
          {error ? <p className="text-sm text-rose-400">{error}</p> : null}
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-emerald-500 py-2.5 font-semibold text-black hover:bg-emerald-400 disabled:opacity-60"
          >
            {loading
              ? "Please wait…"
              : mode === "login"
                ? `Log in as ${role}`
                : `Create ${role} account`}
          </button>
        </form>
        )}

        <p className="mt-6 text-center text-xs text-zinc-600">
          {role === "client" && mode === "register"
            ? "New client? Your trainer must register first."
            : "Wrong role? Tap Trainer or Client above before submitting."}
        </p>
      </div>
    </div>
  );
}

function RoleCard({
  active,
  onClick,
  label,
  hint,
}: {
  active: boolean;
  onClick: () => void;
  label: string;
  hint: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-xl border px-4 py-3 text-left transition ${
        active
          ? "border-emerald-500/50 bg-emerald-500/10 ring-1 ring-emerald-500/30"
          : "border-white/10 bg-white/[0.02] hover:border-white/20"
      }`}
    >
      <span className={`block text-sm font-semibold ${active ? "text-emerald-300" : "text-zinc-200"}`}>{label}</span>
      <span className="mt-0.5 block text-xs text-zinc-500">{hint}</span>
    </button>
  );
}

export default function AuthPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-dvh flex-col items-center justify-center gap-4 bg-[#030508] text-zinc-500">
          <MiraLogo height={40} />
          <span>Loading…</span>
        </div>
      }
    >
      <AuthPageContent />
    </Suspense>
  );
}