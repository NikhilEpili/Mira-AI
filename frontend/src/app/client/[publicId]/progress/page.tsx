import { Suspense } from "react";
import { ProgressPageContent } from "./ProgressPageContent";

export default function ClientProgressPage() {
  return (
    <Suspense fallback={<p className="p-8 text-zinc-500">Loading progress…</p>}>
      <ProgressPageContent />
    </Suspense>
  );
}