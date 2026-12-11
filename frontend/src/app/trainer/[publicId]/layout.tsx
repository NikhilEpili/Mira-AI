"use client";

import { AuthGate } from "@/components/AuthGate";
import { SessionScopeGate } from "@/components/SessionScopeGate";
import { TrainerShell } from "@/components/TrainerShell";

export default function TrainerScopedLayout({ children }: { children: React.ReactNode }) {
  return (
    <AuthGate>
      <SessionScopeGate role="trainer">
        <TrainerShell>{children}</TrainerShell>
      </SessionScopeGate>
    </AuthGate>
  );
}