"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { StatCard } from "@/components/StatCard";
import { apiFetch, TrainerDashboardStats } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";
import { trainerPath } from "@/lib/routes";

export default function TrainerOverviewPage() {
  const params = useParams();
  const publicId = typeof params.publicId === "string" ? params.publicId : "";
  const [stats, setStats] = useState<TrainerDashboardStats | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    void apiFetch<TrainerDashboardStats>("/api/v1/trainer/dashboard", { token })
      .then(setStats)
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <>
      <h1 className="text-3xl font-semibold">Trainer command center</h1>
      <p className="mt-2 text-zinc-400">Monitor clients, plans, and modification requests in one place.</p>
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}
      {stats ? (
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Total clients" value={`${stats.total_clients}`} hint="On your roster" />
          <StatCard label="Active plans" value={`${stats.active_clients}`} hint="Clients with active workouts" />
          <StatCard
            label="Completions"
            value={`${stats.workouts_completed_this_week}`}
            hint="Client workouts this week"
          />
          <StatCard
            label="Pending requests"
            value={`${stats.pending_modification_requests}`}
            hint="Modification approvals"
          />
        </div>
      ) : (
        <p className="mt-8 text-zinc-500">Loading metrics…</p>
      )}
      <div className="mt-10 flex flex-wrap gap-3">
        <Link
          href={publicId ? trainerPath(publicId, "clients") : "/trainer/clients"}
          className="rounded-xl bg-lime-400 px-5 py-2.5 text-sm font-medium text-black hover:bg-lime-300"
        >
          Manage clients
        </Link>
        <Link
          href={publicId ? trainerPath(publicId, "requests") : "/trainer/requests"}
          className="rounded-xl border border-white/15 px-5 py-2.5 text-sm hover:bg-white/5"
        >
          Review requests
        </Link>
      </div>
    </>
  );
}