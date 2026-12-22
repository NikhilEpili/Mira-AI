"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { restoreSession } from "@/lib/api";

export function AuthGate({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    void restoreSession().then((token) => {
      if (cancelled) return;
      if (!token) {
        router.replace("/auth");
        return;
      }
      setReady(true);
    });
    return () => {
      cancelled = true;
    };
  }, [router]);

  if (!ready) {
    return (
      <div className="flex min-h-dvh items-center justify-center bg-[#070b12] text-zinc-400">
        Loading…
      </div>
    );
  }

  return <>{children}</>;
}
