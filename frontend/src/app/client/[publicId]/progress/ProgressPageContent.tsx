"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { RoutineProgressTracker } from "@/components/RoutineProgressTracker";
import { WorkoutHistoryCard, sortWorkoutSessions } from "@/components/WorkoutHistoryCard";
import { apiFetch, ProgressEntry, WorkoutPlan } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";

export function ProgressPageContent() {
  const searchParams = useSearchParams();
  const initialSessionId = useMemo(() => {
    const raw = searchParams.get("session");
    if (!raw) return null;
    const id = Number(raw);
    return Number.isFinite(id) ? id : null;
  }, [searchParams]);

  const [entries, setEntries] = useState<ProgressEntry[]>([]);
  const [recordedOn, setRecordedOn] = useState("");
  const [weight, setWeight] = useState("");
  const [workouts, setWorkouts] = useState("1");
  const [notes, setNotes] = useState("");
  const [activePlan, setActivePlan] = useState<WorkoutPlan | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    const token = getToken();
    if (!token) return;
    const [data, plan] = await Promise.all([
      apiFetch<ProgressEntry[]>("/api/v1/progress", { token }),
      apiFetch<WorkoutPlan | null>("/api/v1/workouts/active", { token }),
    ]);
    setEntries(data);
    setActivePlan(plan);
  }

  useEffect(() => {
    setRecordedOn(new Date().toISOString().slice(0, 10));
    void load().catch((err: Error) => setError(err.message));
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const token = getToken();
    if (!token) return;
    setError(null);
    try {
      await apiFetch("/api/v1/progress", {
        method: "POST",
        token,
        body: {
          recorded_on: recordedOn,
          weight_kg: weight ? Number(weight) : null,
          workouts_completed: Number(workouts),
          notes: notes || null,
        },
      });
      setWeight("");
      setNotes("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save");
    }
  }

  return (
    <div className="scroll-main safe-px safe-pb p-4 md:p-8">
      <h1 className="text-3xl font-semibold">Progress</h1>
      <p className="mt-2 text-zinc-400">
        Log trainer workouts with real sets and weights below. Daily log is optional for weight and streaks.
      </p>

      <RoutineProgressTracker
        plan={activePlan}
        onPlanChange={setActivePlan}
        initialSessionId={initialSessionId}
      />

      <section className="mt-10 space-y-4">
        <h2 className="text-xl font-medium">Completed workouts</h2>
        {activePlan ? (
          sortWorkoutSessions(activePlan.sessions)
            .filter((session) => session.status === "completed")
            .map((session) => <WorkoutHistoryCard key={session.id} session={session} />)
        ) : (
          <p className="text-sm text-zinc-500">No shared plan yet.</p>
        )}
        {activePlan &&
        sortWorkoutSessions(activePlan.sessions).filter((session) => session.status === "completed").length === 0 ? (
          <p className="text-sm text-zinc-500">
            No completed sessions yet — use <strong className="text-zinc-300">Track in Progress</strong> on the Workouts
            tab or save a routine log below.
          </p>
        ) : null}
      </section>

      <h2 className="mt-10 text-xl font-medium">Daily log</h2>
      <form onSubmit={onSubmit} className="mt-4 grid gap-4 rounded-2xl border border-white/10 bg-white/5 p-6 md:grid-cols-4">
        <label className="text-sm">
          <span className="text-zinc-400">Date</span>
          <input
            type="date"
            required
            value={recordedOn}
            onChange={(e) => setRecordedOn(e.target.value)}
            className="mt-1 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2"
          />
        </label>
        <label className="text-sm">
          <span className="text-zinc-400">Weight (kg)</span>
          <input
            type="number"
            step="0.1"
            value={weight}
            onChange={(e) => setWeight(e.target.value)}
            className="mt-1 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2"
          />
        </label>
        <label className="text-sm">
          <span className="text-zinc-400">Workouts today</span>
          <input
            type="number"
            min={0}
            max={3}
            value={workouts}
            onChange={(e) => setWorkouts(e.target.value)}
            className="mt-1 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2"
          />
        </label>
        <div className="flex items-end">
          <button type="submit" className="w-full rounded-xl bg-emerald-500 py-2.5 font-medium text-black">
            Save entry
          </button>
        </div>
        <label className="text-sm md:col-span-4">
          <span className="text-zinc-400">Notes</span>
          <input
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className="mt-1 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2"
          />
        </label>
      </form>
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}
      <div className="mt-8 overflow-hidden rounded-2xl border border-white/10">
        <table className="w-full text-left text-sm">
          <thead className="bg-white/5 text-zinc-400">
            <tr>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Weight</th>
              <th className="px-4 py-3">Workouts</th>
              <th className="px-4 py-3">Notes</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((e) => (
              <tr key={e.id} className="border-t border-white/5">
                <td className="px-4 py-3">{e.recorded_on}</td>
                <td className="px-4 py-3">{e.weight_kg ?? "—"}</td>
                <td className="px-4 py-3">{e.workouts_completed}</td>
                <td className="px-4 py-3 text-zinc-400">{e.notes ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {entries.length === 0 ? <p className="p-4 text-sm text-zinc-500">No entries yet.</p> : null}
      </div>
    </div>
  );
}