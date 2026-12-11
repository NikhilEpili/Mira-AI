"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { clientPath, homePathForUser, trainerPath } from "@/lib/routes";
import { refreshSessionFromApi } from "@/lib/session";
import { getToken } from "@/lib/auth-storage";

type Props = {
  role: "trainer" | "client";
  /** e.g. "workouts" — omitted sends users to their scoped home */
  section?: string;
};

export function LegacyScopedRedirect({ role, section }: Props) {
  const router = useRouter();

  useEffect(() => {
    let cancelled = false;

    async function redirect() {
      const token = getToken();
      if (!token) {
        router.replace("/auth");
        return;
      }
      try {
        const me = await refreshSessionFromApi();
        if (cancelled || !me) return;
        if (me.role !== role) {
          router.replace(homePathForUser(me.role, me.public_id));
          return;
        }
        if (role === "client") {
          router.replace(section ? clientPath(me.public_id, section) : clientPath(me.public_id));
          return;
        }
        router.replace(section ? trainerPath(me.public_id, section) : trainerPath(me.public_id));
      } catch {
        if (!cancelled) router.replace("/auth");
      }
    }

    void redirect();
    return () => {
      cancelled = true;
    };
  }, [router, role, section]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#030508] text-zinc-500">
      Redirecting…
    </div>
  );
}