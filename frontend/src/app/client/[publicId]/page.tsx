"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { MiraMarkdown } from "@/components/MiraMarkdown";
import { apiFetch, CoachMessage, User } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";
import { clientPath } from "@/lib/routes";

type ChatMessage = CoachMessage & { pending?: boolean };

const STARTERS = [
  "I only have 25 minutes today — what should I do?",
  "Suggest a high-protein vegetarian lunch for my goals.",
  "My knee hurts on lunges — what can I swap in?",
  "I missed two workouts this week. How should I adjust?",
];

export default function ClientChatPage() {
  const params = useParams();
  const publicId = typeof params.publicId === "string" ? params.publicId : "";
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [llmConsent, setLlmConsent] = useState<boolean | null>(null);
  const [consentBusy, setConsentBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    void apiFetch<User>("/api/v1/auth/me", { token })
      .then((me) => {
        const consented = Boolean(me.llm_data_consent_at);
        setLlmConsent(consented);
        if (!consented) return;
        return apiFetch<CoachMessage[]>("/api/v1/coach/history", { token }).then(setMessages);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function acceptLlmConsent() {
    const token = getToken();
    if (!token || consentBusy) return;
    setConsentBusy(true);
    setError(null);
    try {
      await apiFetch<{ llm_data_consent_at: string }>("/api/v1/client/llm-consent", {
        method: "POST",
        token,
      });
      setLlmConsent(true);
      const history = await apiFetch<CoachMessage[]>("/api/v1/coach/history", { token });
      setMessages(history);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save consent");
    } finally {
      setConsentBusy(false);
    }
  }

  async function sendMessage(text: string) {
    const token = getToken();
    const trimmed = text.trim();
    if (!token || !trimmed || loading || !llmConsent) return;
    const pendingId = -Date.now();
    const optimistic: ChatMessage = {
      id: pendingId,
      role: "user",
      content: trimmed,
      created_at: new Date().toISOString(),
      pending: true,
    };
    setInput("");
    setMessages((prev) => [...prev, optimistic]);
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<{ history: CoachMessage[] }>("/api/v1/coach/chat", {
        method: "POST",
        token,
        body: { message: trimmed },
      });
      setMessages(res.history);
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== pendingId));
      setInput(trimmed);
      const message = err instanceof Error ? err.message : "Failed to send message";
      setError(message.includes("llm_consent_required") ? "Accept the AI data notice below before chatting." : message);
    } finally {
      setLoading(false);
    }
  }

  async function onSend(e: FormEvent) {
    e.preventDefault();
    await sendMessage(input);
  }

  const profileHref = publicId ? clientPath(publicId, "onboarding") : "/onboarding";

  return (
    <div className="flex h-full min-h-0 flex-1 flex-col overflow-hidden">
      <header className="safe-px shrink-0 border-b border-white/5 py-2.5 md:py-3">
        <p className="text-xs font-medium uppercase tracking-widest text-emerald-400/80">Live coaching</p>
        <h1 className="text-base font-semibold leading-snug text-zinc-100 sm:text-lg">
          Ask Mira anything about training, food, or recovery
        </h1>
      </header>

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
        <div className="scroll-main safe-px space-y-4 py-4 md:py-6">
          {messages.length === 0 && !loading ? (
            <div className="mx-auto max-w-2xl pt-4 text-center">
              <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-emerald-400/20 to-lime-500/10 ring-1 ring-emerald-500/20">
                <span className="text-2xl">✦</span>
              </div>
              <p className="text-zinc-300">Mira knows your profile, plan, and constraints.</p>
              <p className="mt-1 text-sm text-zinc-500">Pick a prompt or type your own question below.</p>
              <div className="mt-6 grid gap-2 sm:grid-cols-2">
                {STARTERS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => void sendMessage(prompt)}
                    className="rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3 text-left text-sm text-zinc-400 transition hover:border-emerald-500/30 hover:bg-emerald-500/5 hover:text-zinc-200"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : null}
          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[min(100%,42rem)] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  m.role === "user"
                    ? "bg-emerald-500/20 text-emerald-50 ring-1 ring-emerald-500/25 whitespace-pre-wrap"
                    : "bg-[#0d1219] text-zinc-200 ring-1 ring-white/10"
                } ${m.pending ? "opacity-90" : ""}`}
              >
                {m.role === "assistant" ? (
                  <span className="mb-1 block text-[10px] font-semibold uppercase tracking-wider text-emerald-400/90">
                    Mira
                  </span>
                ) : null}
                {m.role === "assistant" ? <MiraMarkdown content={m.content} /> : m.content}
              </div>
            </div>
          ))}
          {loading ? (
            <div className="flex justify-start">
              <div className="rounded-2xl bg-[#0d1219] px-4 py-3 ring-1 ring-white/10">
                <span className="text-sm text-zinc-500">Mira is thinking</span>
                <span className="inline-flex gap-1 pl-1">
                  <span className="animate-pulse">.</span>
                  <span className="animate-pulse [animation-delay:150ms]">.</span>
                  <span className="animate-pulse [animation-delay:300ms]">.</span>
                </span>
              </div>
            </div>
          ) : null}
          <div ref={bottomRef} />
        </div>

        {llmConsent === false ? (
          <div className="safe-px safe-pb shrink-0 border-t border-amber-500/20 bg-amber-500/5 py-4">
            <p className="mx-auto max-w-3xl text-sm text-zinc-300">
              Mira sends your messages and relevant profile fields (goals, injuries, diet notes) to our configured AI
              provider to generate coaching replies. Messages are encrypted at rest on our servers; the provider processes
              plaintext per their terms. See{" "}
              <a href="/privacy" className="text-amber-200 underline">
                Privacy &amp; AI
              </a>
              .
            </p>
            <button
              type="button"
              disabled={consentBusy}
              onClick={() => void acceptLlmConsent()}
              className="mx-auto mt-3 block rounded-xl bg-amber-400 px-5 py-2.5 text-sm font-semibold text-black hover:bg-amber-300 disabled:opacity-50"
            >
              {consentBusy ? "Saving…" : "I understand — enable Mira chat"}
            </button>
          </div>
        ) : null}
        <form
          onSubmit={onSend}
          className="safe-px safe-pb shrink-0 border-t border-white/10 bg-[#050608]/90 py-3 backdrop-blur-md"
        >
          {error ? (
            <p className="mb-2 max-w-3xl text-sm text-rose-400">
              {error.includes("profile") ? (
                <>
                  {error} —{" "}
                  <a href={profileHref} className="underline text-rose-300">
                    Complete your profile
                  </a>
                </>
              ) : (
                error
              )}
            </p>
          ) : null}
          <div className="mx-auto flex max-w-3xl gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Message Mira…"
              className="field-input flex-1 rounded-2xl border border-white/10 bg-black/50 px-4 py-3 text-sm outline-none ring-emerald-500/40 placeholder:text-zinc-600 focus:ring-2"
            />
            <button
              type="submit"
              disabled={loading || !input.trim() || llmConsent !== true}
              className="rounded-2xl bg-emerald-500 px-5 py-3 text-sm font-semibold text-black transition hover:bg-emerald-400 disabled:opacity-40"
            >
              Send
            </button>
          </div>
          <p className="mx-auto mt-2 max-w-3xl text-center text-[11px] text-zinc-600">
            Mira adapts answers to your goals and plan — not generic fitness advice.
          </p>
        </form>
      </div>
    </div>
  );
}