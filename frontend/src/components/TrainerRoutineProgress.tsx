"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, RoutineProgressLog } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";

function anomalyLabel(flag: string): string {
  if (flag === "exercise_substitution") return "Exercise swapped";
  if (flag.startsWith("sets_deviation:")) return `Sets off-plan — ${flag.split(":")[1]}`;
  if (flag.startsWith("weight_out_of_range:")) return `Weight check — ${flag.split(":")[1]}`;
  return flag;
}

export function TrainerRoutineProgress({ clientPublicId }: { clientPublicId: string }) {
  const [logs, setLogs] = useState<RoutineProgressLog[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const token = getToken();
    if (!token || !clientPublicId) return;
    const data = await apiFetch<RoutineProgressLog[]>(
      `/api/v1/progress/routines/trainer/${clientPublicId}`,
      { token },
    );
    setLogs(data);
  }, [clientPublicId]);

  useEffect(() => {
    void load().catch((err: Error) => setError(err.message));
  }, [load]);

  if (error) {
    return <p className="mt-6 text-sm text-rose-400">{error}</p>;
  }

  return (
    <section className="mt-10">
      <h2 className="text-xl font-medium">Routine progress (client logs)</h2>
      <p className="mt-1 text-sm text-zinc-400">What the client actually logged — including edits and flagged anomalies.</p>
      <div className="mt-4 space-y-3">
        {logs.length === 0 ? (
          <p className="text-sm text-zinc-500">No routine logs yet.</p>
        ) : (
          logs.map((log) => (
            <article key={log.id} className="rounded-xl border border-white/10 bg-black/20 p-4 text-sm">
              <div className="flex flex-wrap justify-between gap-2">
                <span className="font-medium text-zinc-100">
                  {log.performed_on} · {log.day_label}
                </span>
                <span className="text-xs capitalize text-zinc-500">{log.session_status}</span>
              </div>
              {log.anomaly_flags.length > 0 ? (
                <div className="mt-2 flex flex-wrap gap-1">
                  {log.anomaly_flags.map((flag) => (
                    <span key={flag} className="rounded-full bg-amber-500/15 px-2 py-0.5 text-xs text-amber-200">
                      {anomalyLabel(flag)}
                    </span>
                  ))}
                </div>
              ) : null}
              <ul className="mt-3 space-y-2 text-zinc-400">
                {log.exercises.map((ex, i) => (
                  <li key={`${log.id}-${i}`}>
                    <span className="text-zinc-200">{ex.name}</span>
                    <ul className="mt-1 ml-3 list-disc text-xs">
                      {ex.sets_performed
                        .filter((s) => s.completed)
                        .map((s, j) => (
                          <li key={j}>
                            Set {j + 1}: {s.reps ?? "—"} reps
                            {s.weight_kg != null ? ` @ ${s.weight_kg} kg` : ""}
                          </li>
                        ))}
                    </ul>
                  </li>
                ))}
              </ul>
              {log.client_notes ? <p className="mt-2 text-xs text-zinc-500">Notes: {log.client_notes}</p> : null}
            </article>
          ))
        )}
      </div>
    </section>
  );
}