"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { homePathForUser, isPublicId } from "@/lib/routes";
import { refreshSessionFromApi } from "@/lib/session";
import { getToken } from "@/lib/auth-storage";

type Role = "trainer" | "client";

export function SessionScopeGate({
  children,
  role,
}: {
  children: React.ReactNode;
  role: Role;
}) {
  const router = useRouter();
  const params = useParams();
  const routePublicId = typeof params.publicId === "string" ? params.publicId : null;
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
        if (!isPublicId(routePublicId) || routePublicId !== me.public_id) {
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
  }, [router, role, routePublicId]);

  if (!ready) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#050608] text-zinc-400">
        Loading…
      </div>
    );
  }

  return <>{children}</>;
}