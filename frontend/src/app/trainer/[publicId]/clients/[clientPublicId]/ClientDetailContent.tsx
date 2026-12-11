"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { TrainerRoutineProgress } from "@/components/TrainerRoutineProgress";
import { apiFetch, ClientDetail, WorkoutPlan, WorkoutSession } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";

export function ClientDetailContent() {
  const params = useParams();
  const clientPublicId = typeof params.clientPublicId === "string" ? params.clientPublicId : "";
  const [detail, setDetail] = useState<ClientDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [assigning, setAssigning] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [trainerNotes, setTrainerNotes] = useState("");
  const [editingPlanId, setEditingPlanId] = useState<number | null>(null);
  const [editingSessionId, setEditingSessionId] = useState<number | null>(null);
  const [editJson, setEditJson] = useState("");

  const load = useCallback(async () => {
    const token = getToken();
    if (!token || !clientPublicId) return;
    try {
      const data = await apiFetch<ClientDetail>(`/api/v1/trainer/clients/${clientPublicId}`, { token });
      setDetail(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load client");
    }
  }, [clientPublicId]);

  useEffect(() => {
    void load();
  }, [load]);

  async function generateDraft() {
    const token = getToken();
    if (!token) return;
    setAssigning(true);
    setError(null);
    try {
      await apiFetch<WorkoutPlan>(`/api/v1/trainer/clients/${clientPublicId}/assign-workout`, {
        method: "POST",
        token,
        body: { trainer_notes: trainerNotes, use_mira: true },
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate draft");
    } finally {
      setAssigning(false);
    }
  }

  async function publishDraft(planId: number) {
    const token = getToken();
    if (!token) return;
    setPublishing(true);
    setError(null);
    try {
      await apiFetch(`/api/v1/trainer/plans/${planId}/publish`, { method: "POST", token });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to publish");
    } finally {
      setPublishing(false);
    }
  }

  async function saveSessionEdits(planId: number, sessionId: number) {
    const token = getToken();
    if (!token) return;
    try {
      const exercises = JSON.parse(editJson) as WorkoutSession["exercises"];
      await apiFetch(`/api/v1/trainer/plans/${planId}/sessions/${sessionId}`, {
        method: "PATCH",
        token,
        body: { exercises },
      });
      setEditingSessionId(null);
      setEditingPlanId(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid exercise JSON");
    }
  }

  const draft = detail?.draft_plan;
  const activePlan = detail?.active_plan;
  const clientOutOfSync =
    draft && activePlan ? exerciseFingerprint(draft) !== exerciseFingerprint(activePlan) : Boolean(draft && !activePlan);

  if (!detail) {
    return <p className="text-zinc-500">Loading client…</p>;
  }

  return (
    <>
      <h1 className="text-3xl font-semibold">{detail.display_name}</h1>
      <p className="mt-1 text-zinc-400">{detail.email}</p>
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}

      {detail.profile ? (
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <InfoCard title="Client profile (for Mira)">
            <p>Goal: {detail.profile.primary_goal.replaceAll("_", " ")}</p>
            <p>Level: {detail.profile.fitness_level}</p>
            <p>Environment: {detail.profile.training_environment}</p>
            <p>Days/week: {detail.profile.weekly_workout_days}</p>
            <p>Diet: {detail.profile.diet_type.replaceAll("_", " ")}</p>
            {detail.profile.injuries_notes ? (
              <p className="mt-2 text-amber-200/90">Limitations: {detail.profile.injuries_notes}</p>
            ) : null}
          </InfoCard>
          <InfoCard title="Training setup & diet">
            <p>
              {detail.profile.training_environment === "gym"
                ? "Gym — full standard equipment assumed"
                : detail.profile.equipment_available.join(", ") || "Home — bodyweight only"}
            </p>
            {detail.profile.allergies ? <p className="mt-2">Allergies: {detail.profile.allergies}</p> : null}
            {detail.profile.food_exclusions ? <p className="mt-1">Excludes: {detail.profile.food_exclusions}</p> : null}
          </InfoCard>
        </div>
      ) : (
        <p className="mt-6 text-zinc-500">Client has not submitted a fitness profile yet.</p>
      )}

      <section className="mt-10 rounded-2xl border border-emerald-500/20 bg-emerald-500/5 p-6">
        <h2 className="text-lg font-medium text-emerald-200">Plan with Mira (trainer)</h2>
        <p className="mt-1 text-sm text-zinc-400">
          Mira drafts a program from this profile. You edit if needed, then share with the client.
        </p>
        <textarea
          value={trainerNotes}
          onChange={(e) => setTrainerNotes(e.target.value)}
          rows={3}
          placeholder="Notes for Mira (e.g. prioritize knee-friendly movements, 45-min sessions)"
          className="mt-4 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-sm"
        />
        <button
          type="button"
          disabled={assigning || !detail.profile}
          onClick={() => void generateDraft()}
          className="mt-3 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-black disabled:opacity-50"
        >
          {assigning ? "Mira is drafting…" : "Generate draft with Mira"}
        </button>
      </section>

      {draft && clientOutOfSync ? (
        <p className="mt-6 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-100">
          The client still sees the shared plan below until you push this draft. Edit exercises here, then use{" "}
          <strong>{activePlan ? "Update client's plan" : "Share plan with client"}</strong>.
        </p>
      ) : null}

      {draft ? (
        <PlanBlock
          title="Draft (edit here — not visible to client until shared)"
          plan={draft}
          publishing={publishing}
          publishLabel={activePlan ? "Update client's plan" : "Share plan with client"}
          onPublish={() => void publishDraft(draft.id)}
          editingPlanId={editingPlanId}
          editingSessionId={editingSessionId}
          editJson={editJson}
          onStartEdit={(session) => {
            setEditingPlanId(draft.id);
            setEditingSessionId(session.id);
            setEditJson(JSON.stringify(session.exercises, null, 2));
          }}
          onCancelEdit={() => {
            setEditingSessionId(null);
            setEditingPlanId(null);
          }}
          onSaveEdit={(sessionId) => void saveSessionEdits(draft.id, sessionId)}
          onEditJsonChange={setEditJson}
          editable
        />
      ) : null}

      <TrainerRoutineProgress clientPublicId={clientPublicId} />

      {detail.active_plan ? (
        <PlanBlock
          title="Shared with client (edits here update the client app immediately)"
          plan={detail.active_plan}
          publishing={false}
          editingPlanId={editingPlanId}
          editingSessionId={editingSessionId}
          editJson={editJson}
          onStartEdit={(session) => {
            setEditingPlanId(detail.active_plan!.id);
            setEditingSessionId(session.id);
            setEditJson(JSON.stringify(session.exercises, null, 2));
          }}
          onCancelEdit={() => {
            setEditingSessionId(null);
            setEditingPlanId(null);
          }}
          onSaveEdit={(sessionId) => void saveSessionEdits(detail.active_plan!.id, sessionId)}
          onEditJsonChange={setEditJson}
          editable
          sharedPlan
        />
      ) : (
        <p className="mt-8 text-sm text-zinc-500">No plan shared with the client yet.</p>
      )}
    </>
  );
}

function planDescriptionForTrainer(description: string): string {
  const marker = "\n\nAssigned sessions:";
  const idx = description.indexOf(marker);
  return idx >= 0 ? description.slice(0, idx).trim() : description;
}

function exerciseFingerprint(plan: WorkoutPlan): string {
  return [...plan.sessions]
    .sort((a, b) => a.id - b.id)
    .flatMap((s) => s.exercises.map((ex) => ex.name))
    .join("|");
}

function PlanBlock({
  title,
  plan,
  publishing,
  publishLabel = "Share plan with client",
  onPublish,
  editingSessionId,
  editJson,
  onStartEdit,
  onCancelEdit,
  onSaveEdit,
  onEditJsonChange,
  editable,
  sharedPlan = false,
  editingPlanId = null,
}: {
  title: string;
  plan: WorkoutPlan;
  publishing?: boolean;
  publishLabel?: string;
  onPublish?: () => void;
  editingPlanId?: number | null;
  editingSessionId?: number | null;
  editJson?: string;
  onStartEdit?: (session: WorkoutSession) => void;
  onCancelEdit?: () => void;
  onSaveEdit?: (sessionId: number) => void;
  onEditJsonChange?: (v: string) => void;
  editable: boolean;
  sharedPlan?: boolean;
}) {
  const sessions = [...plan.sessions].sort((a, b) => {
    const da = a.scheduled_on ?? "";
    const db = b.scheduled_on ?? "";
    return da.localeCompare(db) || a.id - b.id;
  });

  return (
    <section className="mt-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-medium">{title}</h2>
        {editable && onPublish ? (
          <button
            type="button"
            disabled={publishing}
            onClick={onPublish}
            className="rounded-xl bg-lime-400 px-4 py-2 text-sm font-medium text-black disabled:opacity-50"
          >
            {publishing ? "Updating…" : publishLabel}
          </button>
        ) : null}
      </div>
      <p className="mt-2 font-medium text-zinc-200">{plan.title}</p>
      {plan.description ? (
        <p className="mt-2 whitespace-pre-wrap text-sm text-zinc-500">{planDescriptionForTrainer(plan.description)}</p>
      ) : null}
      <div className="mt-4 space-y-3">
        {sessions.map((s) => (
          <div key={s.id}>
            <div className="rounded-xl border border-white/10 bg-black/20 p-4 text-sm">
              <div className="flex flex-wrap justify-between gap-2">
                <span className="font-medium">
                  {s.scheduled_on ? `${s.scheduled_on} · ` : ""}
                  {s.day_label}
                </span>
                <StatusPill status={s.status} />
              </div>
              <ul className="mt-2 space-y-1 text-zinc-400">
                {s.exercises.map((ex) => (
                  <li key={`${s.id}-${ex.name}`}>
                    {ex.name} — {ex.sets}×{ex.reps}
                  </li>
                ))}
              </ul>
              {editable && onStartEdit && editingSessionId !== s.id && (!sharedPlan || s.status === "pending") ? (
                <button
                  type="button"
                  onClick={() => onStartEdit(s)}
                  className="mt-3 text-xs text-emerald-300 hover:underline"
                >
                  Edit exercises
                </button>
              ) : null}
            </div>
            {editable &&
            editingPlanId === plan.id &&
            editingSessionId === s.id &&
            onEditJsonChange &&
            onSaveEdit &&
            onCancelEdit ? (
              <div className="mt-2">
                <textarea
                  value={editJson}
                  onChange={(e) => onEditJsonChange(e.target.value)}
                  rows={8}
                  className="w-full rounded-xl border border-white/10 bg-black/50 p-3 font-mono text-xs"
                />
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={() => onSaveEdit(s.id)}
                    className="rounded-lg bg-lime-400 px-3 py-1.5 text-xs text-black"
                  >
                    Save
                  </button>
                  <button type="button" onClick={onCancelEdit} className="rounded-lg border border-white/15 px-3 py-1.5 text-xs">
                    Cancel
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        ))}
      </div>
    </section>
  );
}

function InfoCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
      <h3 className="text-sm font-medium text-zinc-400">{title}</h3>
      <div className="mt-2 text-sm text-zinc-200">{children}</div>
    </div>
  );
}

function StatusPill({ status }: { status: string }) {
  const styles =
    status === "completed"
      ? "bg-lime-400/20 text-lime-300"
      : status === "skipped"
        ? "bg-amber-500/20 text-amber-200"
        : "bg-white/10 text-zinc-400";
  return <span className={`rounded-full px-2 py-0.5 text-xs capitalize ${styles}`}>{status}</span>;
}