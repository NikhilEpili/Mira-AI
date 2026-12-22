import Link from "next/link";

export default function PrivacyPage() {
  return (
    <div className="min-h-dvh bg-[#030508] px-4 py-10 text-zinc-200">
      <div className="mx-auto max-w-2xl">
        <Link href="/" className="text-sm text-zinc-500 hover:text-zinc-300">
          ← Back
        </Link>
        <h1 className="mt-6 text-3xl font-semibold">Privacy &amp; AI processing</h1>
        <div className="mt-6 space-y-4 text-sm leading-relaxed text-zinc-400">
          <p>
            MIRA stores your account, fitness profile, workout plans, and chat history on our API servers. Chat content
            is encrypted at rest (AES-256-GCM). Transport uses HTTPS.
          </p>
          <p>
            When you use Mira AI chat, the API sends your message and selected profile context (for example goals,
            injuries, allergies, and diet preferences) to the configured large-language-model provider (such as OpenAI
            or Google Gemini) to generate a reply. That provider processes data under their own privacy policy and
            terms. We do not sell your data.
          </p>
          <p>
            Crisis or self-harm phrases trigger a fixed safety response; those messages are not sent to the model and
            are stored using a withheld placeholder.
          </p>
          <p>
            You can withdraw from chat by not using the feature. Account deletion is handled by your coach or the
            platform operator. For security reports, see the repository SECURITY.md.
          </p>
        </div>
      </div>
    </div>
  );
}