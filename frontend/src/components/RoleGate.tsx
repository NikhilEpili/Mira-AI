"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { homePathForUser } from "@/lib/routes";
import { refreshSessionFromApi } from "@/lib/session";
import { getToken } from "@/lib/auth-storage";

export function RoleGate({
  children,
  role,
}: {
  children: React.ReactNode;
  role: "trainer" | "client";
}) {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function verify() {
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
        setReady(true);
      } catch {
        if (!cancelled) router.replace("/auth");
      }
    }

    void verify();
    return () => {
      cancelled = true;
    };
  }, [router, role]);

  if (!ready) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#050608] text-zinc-400">
        Loading…
      </div>
    );
  }

  return <>{children}</>;
}