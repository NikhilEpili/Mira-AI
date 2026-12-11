import { Suspense } from "react";
import { ClientDetailContent } from "./ClientDetailContent";

export default function TrainerClientDetailPage() {
  return (
    <Suspense fallback={<p className="text-zinc-500">Loading client…</p>}>
      <ClientDetailContent />
    </Suspense>
  );
}