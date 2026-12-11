import Link from "next/link";
import { MiraLogo } from "@/components/MiraLogo";

export default function Home() {
  return (
    <div className="min-h-dvh bg-[#030508] text-zinc-100">
      <div className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(16,185,129,0.22),_transparent_50%)]" />
        <header className="safe-px relative mx-auto flex max-w-5xl items-center justify-between py-6">
          <Link href="/" className="shrink-0">
            <MiraLogo height={38} priority />
          </Link>
          <Link href="/auth?mode=login&role=client" className="rounded-full border border-white/15 px-4 py-2 text-sm hover:bg-white/5">
            Sign in
          </Link>
        </header>
        <main className="safe-px safe-pb relative mx-auto max-w-5xl pb-24 pt-8 md:pt-14">
          <p className="text-sm font-medium uppercase tracking-[0.25em] text-emerald-400/90">AI fitness coach</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-[1.1] tracking-tight md:text-6xl">
            Talk to Mira. Train smarter every day.
          </h1>
          <p className="mt-6 max-w-2xl text-lg text-zinc-400">
            Mira is a conversational coach that knows your goals, equipment, diet, and workout plan — not another static PDF
            program. Ask for substitutions, meal ideas, and schedule fixes in plain language.
          </p>
          <div className="mt-10 flex flex-wrap gap-4">
            <Link
              href="/auth?mode=register&role=client"
              className="rounded-xl bg-emerald-500 px-6 py-3 font-medium text-black hover:bg-emerald-400"
            >
              Register as client
            </Link>
            <Link
              href="/auth?mode=register&role=trainer"
              className="rounded-xl border border-white/15 px-6 py-3 hover:bg-white/5"
            >
              Register as trainer
            </Link>
          </div>

          <section className="mt-16 rounded-3xl border border-white/10 bg-[#0a1019]/80 p-6 md:p-8">
            <p className="text-xs uppercase tracking-widest text-zinc-500">Example conversation</p>
            <div className="mt-4 space-y-3 text-sm">
              <p className="ml-auto max-w-md rounded-2xl bg-emerald-500/15 px-4 py-3 text-emerald-50">
                I&apos;m traveling with no gym — give me a 30-minute hotel workout.
              </p>
              <p className="max-w-lg rounded-2xl bg-white/5 px-4 py-3 text-zinc-300">
                <span className="text-[10px] font-semibold uppercase text-emerald-400">Mira</span>
                <br />
                Based on your intermediate level and muscle-gain goal, here&apos;s a dumbbell-free circuit…
              </p>
            </div>
          </section>

          <section id="features" className="mt-16 grid gap-6 md:grid-cols-3">
            {[
              {
                title: "Mira AI chat",
                body: "Your main interface — coaching, nutrition prompts, and plan adjustments in one thread.",
              },
              {
                title: "Trainer-linked clients",
                body: "Coaches onboard athletes; each client gets isolated chat history and assigned plans.",
              },
              {
                title: "Plan-aware answers",
                body: "Mira reads your profile and workouts so recommendations stay personal and safe.",
              },
            ].map((f) => (
              <article key={f.title} className="rounded-2xl border border-white/10 bg-white/[0.03] p-6">
                <h2 className="text-lg font-medium">{f.title}</h2>
                <p className="mt-2 text-sm text-zinc-400">{f.body}</p>
              </article>
            ))}
          </section>
        </main>
      </div>
    </div>
  );
}