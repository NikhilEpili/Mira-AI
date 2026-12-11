"use client";

import { MiraChatLayout } from "@/components/MiraChatLayout";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <MiraChatLayout>
      <div className="scroll-main safe-px safe-pb p-4 md:p-8">{children}</div>
    </MiraChatLayout>
  );
}