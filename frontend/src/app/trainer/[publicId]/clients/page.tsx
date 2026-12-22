"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { apiFetch, ClientSummary } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";
import { trainerClientPath } from "@/lib/routes";

export default function TrainerClientsPage() {
  const params = useParams();
  const trainerPublicId = typeof params.publicId === "string" ? params.publicId : "";
  const [clients, setClients] = useState<ClientSummary[]>([]);
  const [q, setQ] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    const token = getToken();
    if (!token) return;
    const path = q.trim() ? `/api/v1/trainer/clients?q=${encodeURIComponent(q.trim())}` : "/api/v1/trainer/clients";
    try {
      const data = await apiFetch<ClientSummary[]>(path, { token });
      setClients(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load clients");
    }
  }, [q]);

  useEffect(() => {
    void load();
  }, [load]);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    const token = getToken();
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      await apiFetch<ClientSummary>("/api/v1/trainer/clients", {
        method: "POST",
        token,
        body: { email, display_name: displayName, password },
      });
      setEmail("");
      setDisplayName("");
      setPassword("");
      setShowForm(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create client");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold">Clients</h1>
          <p className="mt-2 text-zinc-400">Search, add, and open client profiles.</p>
        </div>
        <button
          type="button"
          onClick={() => setShowForm((v) => !v)}
          className="rounded-xl bg-lime-400 px-4 py-2 text-sm font-medium text-black"
        >
          {showForm ? "Cancel" : "Add client"}
        </button>
      </div>
      {showForm ? (
        <form onSubmit={onCreate} className="mt-6 grid gap-3 rounded-2xl border border-white/10 bg-white/5 p-5 md:grid-cols-4">
          <input
            required
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Display name"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            className="rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-sm"
          />
          <input
            required
            type="password"
            minLength={10}
            placeholder="Temporary password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-lime-400 px-4 py-2 text-sm font-medium text-black disabled:opacity-60"
          >
            {loading ? "Creating…" : "Create client"}
          </button>
        </form>
      ) : null}
      <ClientSearch q={q} setQ={setQ} onSubmit={() => void load()} />
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}
      <div className="mt-6 overflow-hidden rounded-2xl border border-white/10">
        <table className="w-full text-left text-sm">
          <thead className="bg-white/5 text-zinc-400">
            <tr>
              <th className="px-4 py-3 font-medium">Client</th>
              <th className="px-4 py-3 font-medium">Goal</th>
              <th className="px-4 py-3 font-medium">Done</th>
              <th className="px-4 py-3 font-medium">Skipped</th>
              <th className="px-4 py-3 font-medium">Pending</th>
            </tr>
          </thead>
          <tbody>
            {clients.map((c) => (
              <tr key={c.id} className="border-t border-white/5 hover:bg-white/[0.02]">
                <td className="px-4 py-3">
                  <Link
                    href={trainerClientPath(trainerPublicId, c.public_id)}
                    className="font-medium text-lime-300 hover:underline"
                  >
                    {c.display_name}
                  </Link>
                  <div className="text-xs text-zinc-500">{c.email}</div>
                </td>
                <td className="px-4 py-3 text-zinc-300">{c.primary_goal?.replaceAll("_", " ") ?? "—"}</td>
                <td className="px-4 py-3">{c.workouts_completed}</td>
                <td className="px-4 py-3">{c.workouts_skipped}</td>
                <td className="px-4 py-3">{c.pending_sessions}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {clients.length === 0 ? <p className="p-6 text-zinc-500">No clients found.</p> : null}
      </div>
    </>
  );
}

function ClientSearch({
  q,
  setQ,
  onSubmit,
}: {
  q: string;
  setQ: (v: string) => void;
  onSubmit: () => void;
}) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit();
      }}
      className="mt-6 flex gap-2"
    >
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search by name or email"
        className="flex-1 rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-sm"
      />
      <button type="submit" className="rounded-xl border border-white/15 px-4 py-2 text-sm hover:bg-white/5">
        Search
      </button>
    </form>
  );
}