"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { apiFetch, WorkoutPlan, WorkoutSession } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";
import { clientPath } from "@/lib/routes";

export default function ClientWorkoutsPage() {
  const params = useParams();
  const publicId = typeof params.publicId === "string" ? params.publicId : "";

  const [plan, setPlan] = useState<WorkoutPlan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [skipId, setSkipId] = useState<number | null>(null);
  const [skipReason, setSkipReason] = useState("");

  const load = useCallback(async () => {
    const token = getToken();
    if (!token) return;
    try {
      const data = await apiFetch<WorkoutPlan | null>("/api/v1/workouts/active", { token });
      setPlan(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load plan");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const refresh = () => void load();
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, [load]);

  async function completeSession(sessionId: number) {
    const token = getToken();
    if (!token) return;
    setBusyId(sessionId);
    try {
      const data = await apiFetch<WorkoutPlan>(`/api/v1/workouts/sessions/${sessionId}/complete`, {
        method: "POST",
        token,
        body: {},
      });
      setPlan(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to mark complete");
    } finally {
      setBusyId(null);
    }
  }

  async function skipSession(sessionId: number) {
    const token = getToken();
    if (!token || !skipReason.trim()) return;
    setBusyId(sessionId);
    try {
      const data = await apiFetch<WorkoutPlan>(`/api/v1/workouts/sessions/${sessionId}/skip`, {
        method: "POST",
        token,
        body: { reason: skipReason.trim() },
      });
      setPlan(data);
      setSkipId(null);
      setSkipReason("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to skip");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="scroll-main safe-px safe-pb p-4 md:p-8">
      <h1 className="text-3xl font-semibold">Workouts</h1>
      <p className="mt-2 text-zinc-400">
        Trainer-assigned sessions appear here. Use <strong className="text-zinc-200">Track in Progress</strong> to log
        sets, reps, and weight for each routine.
      </p>
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}
      {!plan ? (
        <p className="mt-8 text-zinc-500">
          No shared plan yet. Complete your profile, then your trainer will publish workouts here by date.
        </p>
      ) : (
        <PlanSessions
          plan={plan}
          publicId={publicId}
          busyId={busyId}
          skipId={skipId}
          skipReason={skipReason}
          setSkipId={setSkipId}
          setSkipReason={setSkipReason}
          onComplete={(id: number) => void completeSession(id)}
          onSkip={(id: number) => void skipSession(id)}
        />
      )}
    </div>
  );
}

function SessionCard({
  session,
  publicId,
  busyId,
  skipId,
  skipReason,
  setSkipId,
  setSkipReason,
  onComplete,
  onSkip,
}: {
  session: WorkoutSession;
  publicId: string;
  busyId: number | null;
  skipId: number | null;
  skipReason: string;
  setSkipId: (id: number | null) => void;
  setSkipReason: (v: string) => void;
  onComplete: (id: number) => void;
  onSkip: (id: number) => void;
}) {
  const statusLabel =
    session.status === "completed" ? "Done" : session.status === "skipped" ? "Skipped" : null;

  return (
    <article className="rounded-2xl border border-white/10 bg-white/5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-medium">
          {session.scheduled_on ? (
            <span className="text-emerald-300/90">{session.scheduled_on} · </span>
          ) : null}
          {session.day_label}
        </h2>
        {statusLabel ? (
          <span className="rounded-full bg-lime-400/20 px-3 py-1 text-xs text-lime-300">{statusLabel}</span>
        ) : null}
      </div>
      <ul className="mt-4 space-y-2 text-sm text-zinc-300">
        {session.exercises.map((ex) => (
          <li key={`${session.id}-${ex.name}`} className="flex justify-between gap-4 border-b border-white/5 py-2 last:border-0">
            <span>{ex.name}</span>
            <span className="text-zinc-500">
              {ex.sets} × {ex.reps} · {ex.rest_sec}s rest
            </span>
          </li>
        ))}
      </ul>
      {session.status === "pending" ? (
        <>
          <div className="mt-4 flex flex-wrap gap-2">
            {publicId ? (
              <Link
                href={`${clientPath(publicId, "progress")}?session=${session.id}`}
                className="rounded-xl bg-emerald-500 px-4 py-2 text-sm font-medium text-black"
              >
                Track in Progress
              </Link>
            ) : null}
            <button
              type="button"
              disabled={busyId === session.id}
              onClick={() => onComplete(session.id)}
              className="rounded-xl border border-lime-400/40 px-4 py-2 text-sm font-medium text-lime-200 disabled:opacity-50"
            >
              {busyId === session.id ? "Saving…" : "Quick complete"}
            </button>
            <button
              type="button"
              onClick={() => setSkipId(session.id)}
              className="rounded-xl border border-white/15 px-4 py-2 text-sm hover:bg-white/5"
            >
              Skip session
            </button>
          </div>
          {skipId === session.id ? (
            <div className="mt-3 space-y-2">
              <textarea
                value={skipReason}
                onChange={(e) => setSkipReason(e.target.value)}
                placeholder="Why are you skipping? (e.g. no gym access today)"
                rows={2}
                className="w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-sm"
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => onSkip(session.id)}
                  disabled={!skipReason.trim()}
                  className="rounded-lg bg-lime-400 px-3 py-1.5 text-sm text-black disabled:opacity-50"
                >
                  Confirm skip
                </button>
                <button type="button" onClick={() => setSkipId(null)} className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">
                  Cancel
                </button>
              </div>
            </div>
          ) : null}
        </>
      ) : null}
      {session.skip_reason ? <p className="mt-3 text-xs text-zinc-500">Skipped: {session.skip_reason}</p> : null}
    </article>
  );
}

function planSummaryOnly(description: string): string {
  const mira = description.indexOf("\n\nMira review:");
  const trimmed = mira >= 0 ? description.slice(0, mira).trim() : description;
  const marker = "\n\nAssigned sessions:";
  const idx = trimmed.indexOf(marker);
  return idx >= 0 ? trimmed.slice(0, idx).trim() : trimmed;
}

function PlanSessions({
  plan,
  publicId,
  busyId,
  skipId,
  skipReason,
  setSkipId,
  setSkipReason,
  onComplete,
  onSkip,
}: {
  plan: WorkoutPlan;
  publicId: string;
  busyId: number | null;
  skipId: number | null;
  skipReason: string;
  setSkipId: (id: number | null) => void;
  setSkipReason: (v: string) => void;
  onComplete: (id: number) => void;
  onSkip: (id: number) => void;
}) {
  const sessions = [...plan.sessions]
    .filter((session) => session.status === "pending" || session.status === "skipped")
    .sort((a, b) => {
      const da = a.scheduled_on ?? "";
      const db = b.scheduled_on ?? "";
      return da.localeCompare(db) || a.id - b.id;
    });

  return (
    <div className="mt-8 space-y-6">
      <div className="rounded-2xl border border-lime-400/20 bg-lime-400/5 p-5">
        <h2 className="text-xl font-semibold text-lime-100">{plan.title}</h2>
        {plan.description ? (
          <p className="mt-2 whitespace-pre-wrap text-sm text-zinc-400">{planSummaryOnly(plan.description)}</p>
        ) : null}
      </div>
      {sessions.length === 0 ? (
        <p className="rounded-2xl border border-white/10 bg-white/5 p-5 text-sm text-zinc-400">
          You&apos;re caught up on assigned sessions. When your trainer shares a new block, it will appear here by date.
        </p>
      ) : (
        sessions.map((session) => (
          <SessionCard
            key={session.id}
            session={session}
            publicId={publicId}
            busyId={busyId}
            skipId={skipId}
            skipReason={skipReason}
            setSkipId={setSkipId}
            setSkipReason={setSkipReason}
            onComplete={onComplete}
            onSkip={onSkip}
          />
        ))
      )}
    </div>
  );
}