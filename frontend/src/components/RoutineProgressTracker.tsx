"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  apiFetch,
  ExerciseLogItem,
  RoutineProgressLog,
  SetPerformed,
  WorkoutPlan,
  WorkoutSession,
} from "@/lib/api";
import { getToken } from "@/lib/auth-storage";

function seedFromSession(session: WorkoutSession): ExerciseLogItem[] {
  return session.exercises.map((ex) => ({
    name: ex.name,
    prescription_sets: ex.sets,
    prescription_reps: ex.reps,
    prescription_rest_sec: ex.rest_sec,
    sets_performed: Array.from({ length: ex.sets }, () => ({
      reps: null,
      weight_kg: null,
      completed: false,
    })),
  }));
}

function anomalyLabel(flag: string): string {
  if (flag === "exercise_substitution") return "Exercise changed from plan";
  if (flag.startsWith("sets_deviation:")) return `Set count differs — ${flag.split(":")[1]}`;
  if (flag.startsWith("no_completed_sets:")) return `No completed sets — ${flag.split(":")[1]}`;
  if (flag.startsWith("weight_out_of_range:")) return `Unusual weight — ${flag.split(":")[1]}`;
  if (flag.startsWith("reps_out_of_range:")) return `Unusual reps — ${flag.split(":")[1]}`;
  return flag;
}

export function RoutineProgressTracker({
  plan,
  onPlanChange,
  initialSessionId,
}: {
  plan: WorkoutPlan | null;
  onPlanChange?: (plan: WorkoutPlan | null) => void;
  initialSessionId?: number | null;
}) {
  const [logs, setLogs] = useState<RoutineProgressLog[]>([]);
  const [sessionId, setSessionId] = useState<number | "">("");
  const [performedOn, setPerformedOn] = useState("");
  const [exercises, setExercises] = useState<ExerciseLogItem[]>([]);
  const [clientNotes, setClientNotes] = useState("");
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editingRevision, setEditingRevision] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const sessions = useMemo(() => {
    if (!plan) return [];
    return [...plan.sessions].sort((a, b) => {
      const da = a.scheduled_on ?? "";
      const db = b.scheduled_on ?? "";
      return da.localeCompare(db) || a.id - b.id;
    });
  }, [plan]);

  const selectedSession = sessions.find((s) => s.id === sessionId) ?? null;

  const load = useCallback(async () => {
    const token = getToken();
    if (!token) return;
    const data = await apiFetch<RoutineProgressLog[]>("/api/v1/progress/routines", { token });
    setLogs(data);
  }, []);

  useEffect(() => {
    setPerformedOn(new Date().toISOString().slice(0, 10));
    void load().catch((err: Error) => setError(err.message));
  }, [load]);

  useEffect(() => {
    if (initialSessionId == null || !plan) return;
    const match = plan.sessions.find((s) => s.id === initialSessionId);
    if (!match) return;
    setSessionId(initialSessionId);
    if (match.scheduled_on) {
      setPerformedOn(match.scheduled_on);
    }
    document.getElementById("routine-progress")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [initialSessionId, plan]);

  useEffect(() => {
    if (!selectedSession) return;
    const existing = logs.find((l) => l.session_id === selectedSession.id && l.performed_on === performedOn);
    if (existing) {
      setExercises(existing.exercises);
      setClientNotes(existing.client_notes ?? "");
      setEditingId(existing.id);
      setEditingRevision(existing.revision);
    } else {
      setExercises(seedFromSession(selectedSession));
      setClientNotes("");
      setEditingId(null);
      setEditingRevision(null);
    }
  }, [selectedSession, performedOn, logs]);

  function resetForm() {
    setSessionId("");
    setEditingId(null);
    setEditingRevision(null);
    setExercises([]);
    setClientNotes("");
    setPerformedOn(new Date().toISOString().slice(0, 10));
  }

  function beginEdit(log: RoutineProgressLog) {
    setSessionId(log.session_id);
    setPerformedOn(log.performed_on);
    setExercises(log.exercises);
    setClientNotes(log.client_notes ?? "");
    setEditingId(log.id);
    setEditingRevision(log.revision);
    setError(null);
  }

  function updateSet(exIdx: number, setIdx: number, patch: Partial<SetPerformed>) {
    setExercises((prev) =>
      prev.map((ex, i) =>
        i !== exIdx
          ? ex
          : {
              ...ex,
              sets_performed: ex.sets_performed.map((s, j) => (j === setIdx ? { ...s, ...patch } : s)),
            },
      ),
    );
  }

  function addSet(exIdx: number) {
    setExercises((prev) =>
      prev.map((ex, i) =>
        i !== exIdx
          ? ex
          : {
              ...ex,
              sets_performed: [...ex.sets_performed, { reps: null, weight_kg: null, completed: true }],
            },
      ),
    );
  }

  function removeSet(exIdx: number, setIdx: number) {
    setExercises((prev) =>
      prev.map((ex, i) =>
        i !== exIdx
          ? ex
          : { ...ex, sets_performed: ex.sets_performed.filter((_, j) => j !== setIdx) },
      ),
    );
  }

  function updateExerciseName(exIdx: number, name: string) {
    setExercises((prev) => prev.map((ex, i) => (i === exIdx ? { ...ex, name } : ex)));
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const token = getToken();
    if (!token || sessionId === "" || exercises.length === 0) return;
    setSaving(true);
    setError(null);
    try {
      const body = {
        session_id: sessionId,
        performed_on: performedOn,
        exercises,
        client_notes: clientNotes || null,
        mark_session_complete: true,
        expected_revision: editingRevision ?? undefined,
        idempotency_key: editingId ? undefined : `save-${sessionId}-${performedOn}-${Date.now()}`,
      };
      if (editingId !== null && editingRevision !== null) {
        await apiFetch<RoutineProgressLog>(`/api/v1/progress/routines/${editingId}`, {
          method: "PUT",
          token,
          body: { ...body, expected_revision: editingRevision },
        });
      } else {
        await apiFetch<RoutineProgressLog>("/api/v1/progress/routines", {
          method: "POST",
          token,
          body,
        });
      }
      await load();
      const token2 = getToken();
      if (token2) {
        const [refreshed, freshPlan] = await Promise.all([
          apiFetch<RoutineProgressLog[]>("/api/v1/progress/routines", { token: token2 }),
          apiFetch<WorkoutPlan | null>("/api/v1/workouts/active", { token: token2 }),
        ]);
        onPlanChange?.(freshPlan);
        const saved = refreshed.find((l) => l.session_id === sessionId && l.performed_on === performedOn);
        if (saved) {
          setEditingId(saved.id);
          setEditingRevision(saved.revision);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save routine log");
    } finally {
      setSaving(false);
    }
  }

  if (!plan) {
    return (
      <p className="mt-4 text-sm text-zinc-500">
        When your trainer shares a program, you can log each routine here with actual sets, reps, and weights.
      </p>
    );
  }

  return (
    <section id="routine-progress" className="mt-8 space-y-6 rounded-2xl border border-emerald-500/30 bg-emerald-500/5 p-6">
      <div>
        <h2 className="text-xl font-semibold text-emerald-100">Track trainer workout</h2>
        <p className="mt-1 text-sm text-zinc-300">
          Choose a session from your trainer&apos;s plan, log sets/reps/weight, and save. You can edit later — your trainer
          sees what you logged.
        </p>
      </div>

      <form onSubmit={onSubmit} className="space-y-4 rounded-2xl border border-white/10 bg-black/30 p-6">
        <div className="grid gap-4 md:grid-cols-3">
          <label className="text-sm md:col-span-2">
            <span className="text-zinc-400">Routine</span>
            <select
              required
              value={sessionId}
              onChange={(e) => {
                const val = e.target.value;
                setSessionId(val ? Number(val) : "");
                setEditingId(null);
                setEditingRevision(null);
              }}
              className="mt-1 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2"
            >
              <option value="">Choose session…</option>
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.scheduled_on ? `${s.scheduled_on} · ` : ""}
                  {s.day_label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="text-zinc-400">Performed on</span>
            <input
              type="date"
              required
              value={performedOn}
              onChange={(e) => setPerformedOn(e.target.value)}
              className="mt-1 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2"
            />
          </label>
        </div>

        {selectedSession && exercises.length > 0 ? (
          <div className="space-y-4">
            {exercises.map((ex, exIdx) => (
              <div key={`${ex.name}-${exIdx}`} className="rounded-xl border border-white/10 bg-black/20 p-4">
                <div className="flex flex-wrap items-end justify-between gap-2">
                  <label className="min-w-[12rem] flex-1 text-sm">
                    <span className="text-zinc-500">Exercise</span>
                    <input
                      value={ex.name}
                      onChange={(e) => updateExerciseName(exIdx, e.target.value)}
                      className="mt-1 w-full rounded-lg border border-white/10 bg-black/40 px-2 py-1.5"
                    />
                  </label>
                  <p className="text-xs text-zinc-500">
                    Plan: {ex.prescription_sets ?? "—"} × {ex.prescription_reps ?? "—"}
                    {ex.prescription_rest_sec ? ` · ${ex.prescription_rest_sec}s rest` : ""}
                  </p>
                </div>
                <div className="mt-3 space-y-2">
                  {ex.sets_performed.map((set, setIdx) => (
                    <div key={setIdx} className="flex flex-wrap items-center gap-2 text-sm">
                      <span className="w-8 text-zinc-500">#{setIdx + 1}</span>
                      <input
                        type="number"
                        min={0}
                        placeholder="Reps"
                        value={set.reps ?? ""}
                        onChange={(e) =>
                          updateSet(exIdx, setIdx, {
                            reps: e.target.value === "" ? null : Number(e.target.value),
                          })
                        }
                        className="w-20 rounded-lg border border-white/10 bg-black/40 px-2 py-1"
                      />
                      <input
                        type="number"
                        min={0}
                        step="0.5"
                        placeholder="kg"
                        value={set.weight_kg ?? ""}
                        onChange={(e) =>
                          updateSet(exIdx, setIdx, {
                            weight_kg: e.target.value === "" ? null : Number(e.target.value),
                          })
                        }
                        className="w-24 rounded-lg border border-white/10 bg-black/40 px-2 py-1"
                      />
                      <label className="flex items-center gap-1 text-xs text-zinc-400">
                        <input
                          type="checkbox"
                          checked={set.completed}
                          onChange={(e) => updateSet(exIdx, setIdx, { completed: e.target.checked })}
                        />
                        Done
                      </label>
                      <button
                        type="button"
                        onClick={() => removeSet(exIdx, setIdx)}
                        className="text-xs text-zinc-500 hover:text-rose-300"
                      >
                        Remove
                      </button>
                    </div>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => addSet(exIdx)}
                  className="mt-2 text-xs text-emerald-300 hover:underline"
                >
                  + Add set
                </button>
              </div>
            ))}
          </div>
        ) : null}

        <label className="block text-sm">
          <span className="text-zinc-400">Session notes</span>
          <input
            value={clientNotes}
            onChange={(e) => setClientNotes(e.target.value)}
            placeholder="Optional — how it felt, swaps you made"
            className="mt-1 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2"
          />
        </label>

        <div className="flex flex-wrap gap-2">
          <button
            type="submit"
            disabled={saving || sessionId === ""}
            className="rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-medium text-black disabled:opacity-50"
          >
            {saving ? "Saving…" : editingId ? "Update log" : "Save routine log"}
          </button>
          {editingId ? (
            <button
              type="button"
              onClick={resetForm}
              className="rounded-xl border border-white/15 px-4 py-2.5 text-sm hover:bg-white/5"
            >
              New entry
            </button>
          ) : null}
        </div>
        {error ? <p className="text-sm text-rose-400">{error}</p> : null}
      </form>

      <div className="space-y-3">
        <h3 className="text-lg font-medium">Logged routines</h3>
        {logs.length === 0 ? (
          <p className="text-sm text-zinc-500">No routine logs yet.</p>
        ) : (
          logs.map((log) => (
            <article key={log.id} className="rounded-2xl border border-white/10 bg-white/5 p-5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h4 className="font-medium">
                    {log.performed_on} · {log.day_label}
                  </h4>
                  {log.scheduled_on ? (
                    <p className="text-xs text-zinc-500">Scheduled {log.scheduled_on}</p>
                  ) : null}
                </div>
                <div className="flex flex-wrap gap-2">
                  {log.anomaly_flags.map((flag) => (
                    <span
                      key={flag}
                      className="rounded-full bg-amber-500/15 px-2 py-0.5 text-xs text-amber-200"
                      title={flag}
                    >
                      {anomalyLabel(flag)}
                    </span>
                  ))}
                  <button
                    type="button"
                    onClick={() => beginEdit(log)}
                    className="rounded-lg border border-white/15 px-3 py-1 text-xs hover:bg-white/5"
                  >
                    Edit
                  </button>
                </div>
              </div>
              <ul className="mt-3 space-y-2 text-sm text-zinc-300">
                {log.exercises.map((ex, i) => {
                  const done = ex.sets_performed.filter((s) => s.completed);
                  const weights = done
                    .map((s) => s.weight_kg)
                    .filter((w): w is number => w != null && !Number.isNaN(w));
                  const maxKg = weights.length ? Math.max(...weights) : null;
                  return (
                    <li key={`${log.id}-${ex.name}-${i}`} className="border-b border-white/5 pb-2 last:border-0">
                      <span className="font-medium">{ex.name}</span>
                      <span className="text-zinc-500">
                        {" "}
                        — {done.length} set{done.length === 1 ? "" : "s"}
                        {maxKg != null ? ` · up to ${maxKg} kg` : ""}
                      </span>
                    </li>
                  );
                })}
              </ul>
              {log.client_notes ? <p className="mt-2 text-xs text-zinc-500">{log.client_notes}</p> : null}
            </article>
          ))
        )}
      </div>
    </section>
  );
}