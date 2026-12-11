import { WorkoutSession } from "@/lib/api";

export function sortWorkoutSessions(sessions: WorkoutSession[]): WorkoutSession[] {
  return [...sessions].sort((a, b) => {
    const da = a.scheduled_on ?? "";
    const db = b.scheduled_on ?? "";
    return da.localeCompare(db) || a.id - b.id;
  });
}

export function WorkoutHistoryCard({ session }: { session: WorkoutSession }) {
  const statusLabel =
    session.status === "completed" ? "Done" : session.status === "skipped" ? "Skipped" : session.status;

  return (
    <article className="rounded-2xl border border-white/10 bg-white/5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-medium">
          {session.scheduled_on ? <span className="text-emerald-300/90">{session.scheduled_on} · </span> : null}
          {session.day_label}
        </h3>
        <span
          className={`rounded-full px-3 py-1 text-xs capitalize ${
            session.status === "completed"
              ? "bg-lime-400/20 text-lime-300"
              : session.status === "skipped"
                ? "bg-amber-500/20 text-amber-200"
                : "bg-white/10 text-zinc-400"
          }`}
        >
          {statusLabel}
        </span>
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
      {session.skip_reason ? <p className="mt-3 text-xs text-zinc-500">Skipped: {session.skip_reason}</p> : null}
      {session.notes ? <p className="mt-3 text-xs text-zinc-500">Notes: {session.notes}</p> : null}
    </article>
  );
}