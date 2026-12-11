"use client";

import { useEffect, useState } from "react";
import { apiFetch, ModificationRequest } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";

export default function TrainerRequestsPage() {
  const [requests, setRequests] = useState<ModificationRequest[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  async function load() {
    const token = getToken();
    if (!token) return;
    try {
      const data = await apiFetch<ModificationRequest[]>("/api/v1/trainer/modification-requests", { token });
      setRequests(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load requests");
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function resolve(id: number, action: "approve" | "reject") {
    const token = getToken();
    if (!token) return;
    setBusyId(id);
    try {
      await apiFetch(`/api/v1/trainer/modification-requests/${id}/${action}`, {
        method: "POST",
        token,
        body: { trainer_response: action === "approve" ? "Approved — we'll update your plan." : "Not at this time." },
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <>
      <h1 className="text-3xl font-semibold">Modification requests</h1>
      <p className="mt-2 text-zinc-400">Workout, nutrition, and program change requests from clients (via Mira chat or the app).</p>
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}
      <div className="mt-8 space-y-4">
        {requests.map((r) => (
          <article key={r.id} className="rounded-2xl border border-white/10 bg-white/5 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="font-medium">{r.client_name}</p>
                <p className="text-xs text-zinc-500">
                  {r.request_type} · {new Date(r.created_at).toLocaleString()}
                </p>
              </div>
              <span className="rounded-full bg-white/10 px-3 py-1 text-xs capitalize">{r.status}</span>
            </div>
            <p className="mt-3 text-sm text-zinc-300">{r.description}</p>
            {r.status === "pending" ? (
              <div className="mt-4 flex gap-2">
                <button
                  type="button"
                  disabled={busyId === r.id}
                  onClick={() => void resolve(r.id, "approve")}
                  className="rounded-lg bg-lime-400 px-4 py-2 text-sm font-medium text-black disabled:opacity-50"
                >
                  Approve
                </button>
                <button
                  type="button"
                  disabled={busyId === r.id}
                  onClick={() => void resolve(r.id, "reject")}
                  className="rounded-lg border border-white/15 px-4 py-2 text-sm disabled:opacity-50"
                >
                  Reject
                </button>
              </div>
            ) : null}
          </article>
        ))}
        {requests.length === 0 ? <p className="text-zinc-500">No requests yet.</p> : null}
      </div>
    </>
  );
}