"use client";

import { AuthGate } from "@/components/AuthGate";
import { MiraChatLayout } from "@/components/MiraChatLayout";
import { SessionScopeGate } from "@/components/SessionScopeGate";

export default function ClientScopedLayout({ children }: { children: React.ReactNode }) {
  return (
    <AuthGate>
      <SessionScopeGate role="client">
        <MiraChatLayout>{children}</MiraChatLayout>
      </SessionScopeGate>
    </AuthGate>
  );
}