"use client";

import { useEffect, useState } from "react";
import { apiFetch, NutritionPlan } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";

export default function ClientNutritionPage() {
  const [plan, setPlan] = useState<NutritionPlan | null>(null);
  const [openDay, setOpenDay] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    void apiFetch<NutritionPlan>("/api/v1/client/meals/suggestions", { token })
      .then(setPlan)
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <div className="scroll-main safe-px safe-pb p-4 md:p-8">
      <h1 className="text-3xl font-semibold">Nutrition</h1>
      <p className="mt-2 max-w-2xl text-zinc-400">
        Seven-day training nutrition with meal timing, daily macros, and micronutrient checks — built for your goal and
        diet type.
      </p>
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}
      {plan ? (
        <div className="mt-8 space-y-6">
          <SummaryCard plan={plan} />
          <div className="space-y-3">
            {plan.days.map((day) => (
              <article key={day.day_label} className="overflow-hidden rounded-2xl border border-white/10 bg-white/5">
                <button
                  type="button"
                  onClick={() => setOpenDay(openDay === day.day_label ? null : day.day_label)}
                  className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left hover:bg-white/[0.03]"
                >
                  <div>
                    <h2 className="text-lg font-medium text-zinc-100">{day.day_label}</h2>
                    <p className="mt-1 text-sm text-zinc-500">{day.training_note}</p>
                  </div>
                  <span className="shrink-0 text-xs text-emerald-300">
                    {openDay === day.day_label ? "Hide" : "Macros & meals"}
                  </span>
                </button>
                {openDay === day.day_label ? (
                  <div className="space-y-5 border-t border-white/10 px-5 py-4">
                    <MacroGrid macros={day.macros} />
                    <div>
                      <h3 className="text-sm font-medium text-zinc-400">Meals</h3>
                      <ul className="mt-2 space-y-3">
                        {day.meals.map((meal) => (
                          <li key={meal.name} className="rounded-xl bg-black/30 p-3 text-sm">
                            <p className="font-medium text-zinc-200">{meal.name}</p>
                            <p className="mt-1 text-zinc-300">{meal.foods}</p>
                            <p className="mt-1 text-xs text-zinc-500">{meal.purpose}</p>
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h3 className="text-sm font-medium text-zinc-400">Micronutrients to watch</h3>
                      <ul className="mt-2 space-y-2 text-sm text-zinc-400">
                        {day.micronutrients.map((m) => (
                          <li key={m.name}>
                            <span className="text-zinc-300">{m.name}</span> — {m.amount}. {m.note}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                ) : null}
              </article>
            ))}
          </div>
          <p className="text-xs text-zinc-500">{plan.disclaimer}</p>
        </div>
      ) : (
        <p className="mt-8 text-zinc-500">Loading plan…</p>
      )}
    </div>
  );
}

function SummaryCard({ plan }: { plan: NutritionPlan }) {
  const t = plan.daily_targets;
  return (
    <div className="rounded-2xl border border-lime-400/20 bg-lime-400/5 p-5">
      <p className="text-sm capitalize text-zinc-500">Diet: {plan.diet_type.replaceAll("_", " ")}</p>
      <p className="mt-2 text-zinc-200">{plan.goal_summary}</p>
      <div className="mt-4">
        <p className="text-xs font-medium uppercase tracking-wide text-zinc-500">Daily targets</p>
        <MacroGrid macros={t} />
      </div>
    </div>
  );
}

function MacroGrid({ macros }: { macros: NutritionPlan["daily_targets"] }) {
  const items = [
    ["Calories", `${macros.calories_kcal} kcal`],
    ["Protein", `${macros.protein_g} g`],
    ["Carbs", `${macros.carbs_g} g`],
    ["Fat", `${macros.fat_g} g`],
    ["Fiber", `${macros.fiber_g} g`],
  ] as const;
  return (
    <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-5">
      {items.map(([label, value]) => (
        <div key={label} className="rounded-xl bg-emerald-500/10 px-3 py-2 text-center">
          <p className="text-xs text-zinc-500">{label}</p>
          <p className="text-sm font-semibold text-emerald-200">{value}</p>
        </div>
      ))}
    </div>
  );
}