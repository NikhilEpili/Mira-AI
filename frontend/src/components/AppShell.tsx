"use client";

import { MiraChatLayout } from "@/components/MiraChatLayout";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <MiraChatLayout>
      <div className="flex-1 overflow-y-auto p-4 md:p-8">{children}</div>
    </MiraChatLayout>
  );
}